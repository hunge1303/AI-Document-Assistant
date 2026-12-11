import * as pdfjsLib from 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/6.5.438/pdf.min.mjs';

globalThis.pdfjsLib = pdfjsLib;
const pdfjsViewer = await import('https://cdnjs.cloudflare.com/ajax/libs/pdf.js/6.5.438/pdf_viewer.mjs')

async function askQuestion(documentId, question) {
    const response = await fetch('/ask', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ document_id: documentId, question: question })
    });

    const data = await response.json();
    
    if (!response.ok) {
        throw new Error(data.error || 'An error occurred while asking the question.');
    }

    return data;
}

function showSources(sources, container) {
    for (const source of sources) {
        const card = document.createElement('div');
        card.className = 'card card-body mb-2';
        card.id = 'sourceCard';

        const heading = document.createElement('strong');
        heading.textContent = `[${source.source_id}] ${source.filename}, page ${source.page_number}`;

        const excerpt = document.createElement('p');
        excerpt.className = 'mb-0 small'
        excerpt.textContent = source.text;

        card.append(heading, excerpt);
        container.appendChild(card);

        card.addEventListener('click', () => jumpToSource(source.page_number, source.snippet));
    }
}

document.addEventListener('DOMContentLoaded', () => {
    console.log('main.js loaded');

    const form = document.getElementById('ask-form');

    if (form) {
        const input = document.getElementById('question');
        const button = document.getElementById('ask-button');
        const answerContainer = document.getElementById('answer');
        const sourceContainer = document.getElementById('source');

        form.addEventListener('submit', async (event) => {
            event.preventDefault();

            const question = input.value.trim();
            if (!question) {
                return;
            }

            button.disabled = true;
            answerContainer.textContent = 'Thinking...';
            sourceContainer.replaceChildren();

            try {
                const data = await askQuestion(form.dataset.documentId, question);
                answerContainer.textContent = data.answer;
                showSources(data.sources, sourceContainer);
            } catch (error) {
                answerContainer.textContent = `Error: ${error.message}`;
            } finally {
                button.disabled = false;
            }
        });
    }
});

const toggleBtn = document.getElementById('toggle-viewer');
const viewerPanel = document.getElementById('viewer-panel');

function openViewer() {
    viewerPanel.style.display = "block";
    toggleBtn.textContent = "Close Document"
}

toggleBtn.addEventListener('click', () => {
    const isVisible = viewerPanel.style.display === "block";
    viewerPanel.style.display = isVisible ? "none" : "block";
    toggleBtn.textContent = isVisible ? "Open Document" : "Close Document";
});

const eventBus = new pdfjsViewer.EventBus();
function jumpToSource(pageNumber, snippet) {
    if (viewerPanel.style.display !== 'block') openViewer();

    const pdfViewer = document.getElementById('pdf-viewer');
    if (pageNumber > 0 && pageNumber <= pdfViewer.children.length) {
        const targetPage = pdfViewer.children[pageNumber - 1];
        targetPage.scrollIntoView({ behavior: 'smooth', block: 'center' });
    } else {
        console.error('Invalid page number:', pageNumber);
    }

    if (snippet && eventBus) {
        eventBus.dispatch('find', {
            type: '',
            query: snippet,
            caseSensitive: false,
            phraseSearch: true,
            highlightAll: true,
            findPrevious: false,
        });
    }
    else {
        console.error('Snippet is empty or eventBus is not defined.');
    }
}