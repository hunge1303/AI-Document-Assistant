import os
import pymupdf
from langchain_text_splitters import RecursiveCharacterTextSplitter

def extract_pages(pdf_path, min_char_count=50):
    """
    Extracts text from each page of a PDF file.
    Returns a list of dictionaries.
    """

    pages = []
    tessdata = os.getenv('TESSDATA_PREFIX')

    with pymupdf.open(pdf_path) as doc:
        for page_number, page in enumerate(doc, start=1):
            native_text = page.get_text("text").strip()

            #OCR for scanned pages
            if len(native_text) < min_char_count:
                try:
                    tp = page.get_textpage_ocr(dpi=200, full=True, tessdata=tessdata)
                    ocr_text = page.get_text("text", textpage=tp).strip()
                except RuntimeError:
                    print(f"Warning: OCR failed for page {page_number}. Using native text instead.")
                    ocr_text = native_text

                if ocr_text:
                    pages.append({
                        "page_number": page_number,
                        "type": "text",
                        "text": ocr_text,
                        "snippet": " ".join(ocr_text.split()[5:10])
                    })
                continue

            #Detect tables
            tables = page.find_tables()
            table_rects = [pymupdf.Rect(t.bbox) for t in tables]

            #Extract text blocks and filter out those that overlap with tables
            text_blocks = []
            for block in page.get_text('blocks'):
                if block[6] != 0:
                    continue
                    
                cx = (block[0] + block[2]) / 2
                cy = (block[1] + block[3]) / 2
                inside_table = any(r.x0 <= cx <= r.x1 and r.y0 <= cy <= r.y1 for r in table_rects)

                if not inside_table:
                    text_blocks.append(block[4].strip())


            page_text = "\n\n".join(text_blocks)

            if page_text:
                pages.append({
                    "page_number": page_number,
                    "type": "text",
                    "text": page_text,
                    "snippet": " ".join(page_text.split()[5:10])
                })

            #Store table as markdown
            for table in tables:
                md_table = table.to_markdown().strip()
                if md_table:
                    pages.append({
                        "page_number": page_number,
                        "type": "table",
                        "text": md_table,
                        "snippet": " ".join(md_table.split()[5:10])
                    })

    return pages

def create_chunks(pages, document_id, filename, chunk_size=1000, chunk_overlap=100):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", " ", ""],
        length_function=len
    )

    chunks = []
    chunk_index = 0

    for page in pages:
        if page['type'] == 'text':
            page_chunks = splitter.split_text(page["text"])

            for chunk_text in page_chunks:
                chunk = {
                    "chunk_id": f"{document_id}_c{chunk_index}",
                    "text": chunk_text,
                    "metadata": {
                        "document_id": document_id,
                        "filename": filename,
                        "type": page["type"],
                        "snippet": page["snippet"],
                        "page_number": page["page_number"],
                        "chunk_index": chunk_index,
                    }
                }

                chunks.append(chunk)
                chunk_index += 1
        elif page['type'] == 'table':
            chunk = {
                "chunk_id": f"{document_id}_c{chunk_index}",
                "text": page["text"],
                "metadata": {
                    "document_id": document_id,
                    "filename": filename,
                    "type": page["type"],
                    "snippet": page["snippet"],
                    "page_number": page["page_number"],
                    "chunk_index": chunk_index,
                }
            }

            chunks.append(chunk)
            chunk_index += 1
    return chunks
