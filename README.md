# AI Document Assistant

AI Document Assistant is a web application where you can upload and ask questions about your PDFs and get answers that cite their sources.

#### Video Demo: https://youtu.be/A0aFfnRU9nA

## Description

AI Document Assistant is a web app built around **Retrieval-Augmented Generation (RAG)**. Large language models sometimes might not be aware of specific content that is not included in its training data, leading to hallucinations, or incorrect guesses. RAG addresses this issue by providing the LLM with additional context that is retrieved from relevant data from the documents given.

Start by uploading a PDF, then ask a question, and the app finds the most relevant passages in your document. After that, the relevant chunks are sent to Claude as context along with your question. Finally, the app shows the answer together with the sources it used. Every source can be clicked to jump straight to its respective page in the PDF viewer with the matching text highlighted.

I built this as my final project for Harvard's CS50 course, and to learn how AI applications work end to end: parsing documents, embeddings, vector search, calling an LLM through an API, and connecting it all to a web interface.

## Features

- Upload a PDF and ask questions about it
- Answers are grounded in the document. The model is instructed to answer only from the retrieved passages, to say which source it used, and to say that the document does not contain the answer if so
- Click a source to open the PDF at the right page with the matching text highlighted
- Scanned and image-only pages are handled with an OCR fallback
- A small scrollable PDF viewer next to the answer

## Screenshots

| Upload page | Asking a question | Answer | Sources |
| --- | --- | --- | --- |
| ![Upload page](screenshots/Upload.png) | ![Query page](screenshots/Query.png) | ![Answer](screenshots/Answer.png) | ![Sources](screenshots/Source.png) |

## How it works

```
PDF -> extract text (OCR if needed) -> split into chunks -> embed chunks
    -> store vectors in ChromaDB

Question -> embed question -> find the 8 closest chunks -> build a prompt
         -> Claude Haiku 5.5 -> answer + ranked sources -> PDF viewer highlights the source
```

1. **Parsing.** PyMuPDF extracts the text of each page. If a page has fewer than 50 characters, it is treated as scanned or image-only and PyMuPDF's built-in OCR (using Tesseract) reads it instead.
2. **Chunking.** LangChain's recursive text splitter cuts the text into chunks of 1000 characters with 100 characters of overlap, so a sentence cut at a boundary still appears whole in one of the chunks.
3. **Embedding.** Each chunk is turned into a vector with the `all-MiniLM-L6-v2` sentence-transformers model. Chunks with similar meaning end up close together.
4. **Storage.** The vectors are stored in a persistent ChromaDB collection on disk, using cosine distance.
5. **Retrieval.** For longer documents, the question is embedded with the same model, and the 8 closest chunks are retrieved.
6. **Short documents.** If a document has fewer than 10,000 characters, the app skips retrieval and sends the whole document to Claude, so no context is lost to chunking.
7. **Generation.** The retrieved chunks (or the whole document, if it is short) and the question are sent to Claude Haiku 5.5 through the Anthropic API with strict instructions to answer only from the supplied sources.
8. **Display.** The answer is shown with its sources. Clicking a source tells PDF.js to go to that page and search for the source text, which highlights it.


## Tech stack

Python 3.14, Flask, PyMuPDF (with Tesseract OCR), LangChain text splitters, sentence-transformers, ChromaDB, NumPy, the Anthropic API (Claude Haiku 5.5), PDF.js, JavaScript, HTML and CSS.

## Project structure

```
app.py                       Flask app: routes for uploading, asking, and serving PDFs
requirements.txt             Python dependencies
services/
  pdf_parser.py              Extracts text with PyMuPDF, falls back to OCR, and chunks the text
  embeddings.py              Turns chunks and questions into vectors with sentence-transformers
  vector_store_chroma.py     Stores vectors in ChromaDB and searches for the closest chunks
  vector_store_numpy.py      A from-scratch vector search in NumPy (see Design decisions)
  llm_service.py             Builds the prompt and calls Claude through the API
  rag_service.py             Ties it together: retrieve chunks, ask the LLM, return answer and sources
static/
  main.js                    Front-end logic, including the click-to-highlight behaviour
  style.css                  Styling
templates/
  layout.html                Shared page layout
  index.html                 Upload page
  ask.html                   Question, answer, sources and PDF viewer
data/                        Uploaded PDFs, chunk JSON files and the ChromaDB database (not tracked by git)
screenshots/                 Images used in this README
```

## Getting started

### Prerequisites

- Python 3.14 (the version I developed with)
- An [Anthropic API key](https://console.anthropic.com/).
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) (Windows installer). Only needed for scanned PDFs, but the app expects the path to be configured

### Installation

```bash
git clone <your-repo-url>
cd <your-repo-folder>
python -m venv venv
venv\Scripts\activate          # Windows (use source venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
```

### Configuration

Create a `.env` file in the project root:

```
ANTHROPIC_API_KEY=your-key-here
TESSDATA_PREFIX=C:/Program Files/Tesseract-OCR/tessdata
```

`TESSDATA` must point to the `tessdata` folder of your Tesseract installation. The app uses English language data.

### Run

```bash
flask run
```

Then open http://127.0.0.1:5000 in your browser.

The first time the app loads the embedding model, `all-MiniLM-L6-v2` (about 90 MB) is downloaded automatically and cached, so the first run needs an internet connection and is slower.

## Design decisions

**RAG instead of sending the whole PDF:** Documents can have dozens or hundreds of pages, and sending all of that with every question would be slow and expensive. It can also go over the model's limits, or dilute the context. Instead, the app retrieves a handful of relevant chunks for each question, keeping requests small and letting you see which passages an answer is based on.

**Whole document for short files:** Chunking can lead to losing some context, as the answer to a question may sit in a passage that didn't make it to the top 8, or depend on how two parts of the document relate, and general questions such as summarize this document won't work. A document under 10000 characters is small enough to send as it is, so the model sees everything.

**PyMuPDF with an OCR fallback:** For normal PDFs, PyMuPDF is fast and gives clean text. However, for scanned pages, it will not be able to return any text, so I used PyMuPDF's built-in OCR to scan any page with fewer than 50 characters. Other pages are processed as normal, without being slowed down by OCR.

**Recursive chunking, 1000 characters with 100 overlap:** The splitter tries to cut the text at paragraph and sentence boundaries first, which helps keep ideas together. At 1000 characters, a chunk carries enough context while staying focused on one topic. The 100-character overlap protects sentence that fall on a boundary.

**`all-MiniLM-L6-v2` embeddings:** This is a small model and runs quickly on a normal laptop without a dedicated GPU. It costs nothing per use and still give good semantic search quality for English text.

**ChromaDB with cosine distance:** To measure how close two pieces of text are in meaning, I used cosine distance to compare their vectors, which are saved locally to disk by ChromaDB.

**A NumPy version of the vector search:** Before using ChromaDB, I wrote `vector_store_numpy.py` to understand how a distance search works: measure the distance between the question vector and every chunk vector, then sort. It is not used by the app, but it helped me understand what a vector database is doing underneath, so I kept it in the project for reference.

**Retrieving 8 chunks:** With fewer chunks, there's a risk of missing the passage that holds the answer, while adding more brings noise and make requests cost more, and I found 8 to be a good balance.

**Claude Haiku 5.5:** This is a fast and relatively cheap model, which is sufficient for answering questions about text that it's been handed, keeping the app inexpensive to use.

**A strict prompt:** I engineered the prompt given to the model so that it only answer from the sources it receives and to say which one it used. When the answer isn't there, it has to say the document doesn't provide that information, preventing made-up answers.

**Highlighting with PDF.js's FindController:** Instead of calculating text coordinates myself, I used PDF.js's built-in search to find the source's text on the right page and highlight it.

## Limitations

- Single user only, with no accounts
- Runs locally only and is not deployed
- Uses a paid API, so every question has a small cost
- OCR is not always reliable, especially on low-quality scans
- Only one document can be queried at a time
- Uploaded documents are not saved in the interface: the vectors are stored on disk, but there is no page to reopen a previous document, so after uploading you have to go back to the upload page to switch to another file

## Future work

- A document library so uploaded files can be saved, reopened and deleted
- Searching across multiple documents in one question
- User accounts so that each person has their own documents