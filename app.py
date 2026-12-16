import os
import json
import uuid
import re

from flask import Flask, request, jsonify, render_template, send_from_directory, abort
from werkzeug.utils import secure_filename
import pymupdf
from config import CHUNKS_FOLDER

from services.pdf_parser import extract_pages, create_chunks
from services.vector_store_chroma import store_chunks, search_chunks
from services.rag_service import answer_question_with_sources

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'temp'
app.config['CHUNKS_FOLDER'] = CHUNKS_FOLDER
app.config['PDF_FOLDER'] = os.path.join(app.root_path, 'data', 'pdfs')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB limit


@app.route('/', methods=['GET', 'POST'])
def process_file():
    if request.method == 'POST':
        print(request.files)
        if 'file' not in request.files:
            return jsonify({'error': 'No file part'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No selected file'}), 400

        filename = secure_filename(file.filename)

        if not filename.lower().endswith('.pdf'):
            return jsonify({'error': 'Invalid file type. Only PDF files are allowed.'}), 400

        document_id = uuid.uuid4().hex

        # Save the uploaded file to a temporary location
        if file:
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            os.makedirs(os.path.dirname(temp_path), exist_ok=True)
            file.save(temp_path)

        # Process the file using PyMuPDF
        try:
            pages = extract_pages(temp_path)

            chunks = create_chunks(pages, document_id, filename)

            store_chunks(chunks)

            document_data = {
                "document_id": document_id,
                "filename": filename,
                "total_pages": len(pages),
                "total_chunks": len(chunks),
                "chunks": chunks
            }

            sources = [{"page": page["page_number"], "snippet": page["snippet"]} for page in pages]

            output_path = os.path.join(app.config['CHUNKS_FOLDER'], f"{document_id}.json")
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(
                    document_data, f, ensure_ascii=False, indent=2
                )

            for i, _ in enumerate(chunks):
                print(f"chunk {i}, size: {len(chunks[i]['text'])}")

            os.makedirs(app.config['PDF_FOLDER'], exist_ok=True)
            
            stored_pdf_path = os.path.join(app.config['PDF_FOLDER'], f"{document_id}.pdf")
            os.replace(temp_path, stored_pdf_path)
        
        except Exception as e:
            app.logger.exception(f"Error processing file: {e}")
            return jsonify({'error': 'Error processing file'}), 500
        
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

        return render_template('ask.html', document_id=document_id, filename=filename)
    return render_template('index.html')


@app.route('/ask', methods=['POST'])
def ask_question():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON data'}), 400

    question = data.get('question')
    document_id = data.get('document_id')
    if not isinstance(question, str) or not question.strip():
        return jsonify({'error': 'Question required'}), 400

    if len(question) > 2000:
        return jsonify({'error': 'Question too long'}), 400

    if not isinstance(document_id, str) or not re.fullmatch(r'[0-9a-f]{32}', document_id):
        return jsonify({'error': 'Invalid document ID'}), 400

    chunks_path = os.path.join(app.config['CHUNKS_FOLDER'], f"{document_id}.json")

    if not os.path.isfile(chunks_path):
        return jsonify({'error': 'Document not found'}), 404

    try:
        result = answer_question_with_sources(question.strip(), document_id)
        return jsonify(result), 200
    except Exception:
        app.logger.exception("Error answering question")
        return jsonify({'error': 'Error answering question'}), 502


@app.route('/pdfs/<document_id>')
def view_pdf(document_id):
    if not re.fullmatch(r'[0-9a-f]{32}', document_id):
        abort(404)

    return send_from_directory(
        app.config['PDF_FOLDER'],
        f"{document_id}.pdf",
        as_attachment=False
        )


    
if __name__ == '__main__':
        app.run(debug=True)