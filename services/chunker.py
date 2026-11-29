import pymupdf
from langchain_text_splitters import RecursiveCharacterTextSplitter

def extract_pages(pdf_path):
    """
    Extracts text from each page of a PDF file.
    Returns a list of dictionaries.
    """

    pages = []

    with pymupdf.open(pdf_path) as doc:
        for page_number, page in enumerate(doc, start=1):
            blocks = page.get_text("blocks", sort=True)

            #Keep text blocks only
            text_blocks = [block[4] for block in blocks if block[6] == 0]

            page_text = "\n\n".join(text_blocks)

            pages.append({
                "page_number": page_number,
                "text": page_text
            })
        return pages

def create_chunks(pages, document_id, filename):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
        separators=["\n\n", "\n", " ", ""],
        length_function=len
    )

    chunks = []
    chunk_index = 0

    for page in pages:
        page_chunks = splitter.split_text(page["text"])

        for page_chunk_index, chunk_text in enumerate(page_chunks):
            chunk = {
                "chunk_id": f"{document_id}_c{chunk_index}",
                "text": chunk_text,
                "metadata": {
                    "document_id": document_id,
                    "filename": filename,
                    "page_number": page["page_number"],
                    "chunk_index": chunk_index,
                    "page_chunk_index": page_chunk_index
                }
            }

            chunks.append(chunk)
            chunk_index += 1
    return chunks
