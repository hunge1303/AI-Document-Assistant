import * as pdfjsLib from 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/6.5.438/pdf.min.mjs';

globalThis.pdfjsLib = pdfjsLib;

pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/6.5.438/pdf.worker.min.mjs'

let jumpToSource = () => console.error('PDF viewer is not available on this page');

function cleanSnippet(snippet) {
    if (!snippet.includes('|')) return snippet;

    const cells = snippet
        .replace(/<br\s*\/?>/gi, ' ')
        .split(/\||\r?\n/)
        .map(cell => cell.replace(/[*_'*]/g, '').replace(/\s+/g, ' ').trim())
        .filter(cell => cell && !/^:?-{2,}:?$/.test(cell));
    
    if (cells.length === 0) return '';

    return cells.reduce((longest, cell) =>
        cell.length > longest.length ? cell : longest
    );
}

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
        card.classList.add('source-card');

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
            answerContainer.scrollIntoView({ behavior: 'smooth' });
            showSources(data.sources, sourceContainer);
        } catch (error) {
            answerContainer.textContent = `Error: ${error.message}`;
        } finally {
            button.disabled = false;
        }
    });
}

const pdfjsViewer = await import('https://cdnjs.cloudflare.com/ajax/libs/pdf.js/6.5.438/pdf_viewer.mjs')
if (document.getElementById('viewer-panel')) {
    const toggleBtn = document.getElementById('toggle-viewer');
    const viewerPanel = document.getElementById('viewer-panel');
    const eventBus = new pdfjsViewer.EventBus();
    const linkService = new pdfjsViewer.PDFLinkService({ eventBus });
    const findController = new pdfjsViewer.PDFFindController({ linkService, eventBus });

    const pdfViewer = new pdfjsViewer.PDFViewer({
        container: document.getElementById('viewer-container'),
        viewer: document.getElementById('pdf-viewer'),
        eventBus,
        linkService,
        findController,
    });
    linkService.setViewer(pdfViewer);

    eventBus.on('pagesinit', () => {
        pdfViewer.currentScaleValue = 'page-width';
    });

    const pdfDocument = await pdfjsLib.getDocument({ url: viewerPanel.dataset.pdfUrl }).promise;
    pdfViewer.setDocument(pdfDocument);
    linkService.setDocument(pdfDocument);

    function openViewer() {
        viewerPanel.style.display = 'block';
        toggleBtn.textContent = "Close Document"
        pdfViewer.currentScaleValue = 'page-width';
    }

    function closeViewer() {
        viewerPanel.style.display = 'none';
        toggleBtn.textContent = 'Open Document';
    }

    toggleBtn.addEventListener('click', () => {
        if (viewerPanel.style.display === 'block') {
            closeViewer();
        } else {
            openViewer();
        }
    });

    jumpToSource = function (pageNumber, snippet) {
        if (viewerPanel.style.display !== 'block') openViewer();

        if (pageNumber > 0 && pageNumber <= pdfViewer.pagesCount) {
            pdfViewer.currentPageNumber = pageNumber;
            viewerPanel.scrollIntoView({ behavior: 'smooth' });
        } else {
            console.error('Invalid page number:', pageNumber);
        }

        const query = snippet ? cleanSnippet(snippet) : '';

        if (query) {
            eventBus.dispatch('find', {
                source: window,
                type: '',
                query: query,
                caseSensitive: false,
                phraseSearch: true,
                highlightAll: true,
                findPrevious: false,
            });
        }
        else {
            console.error('Cannot find snippet');
        }
    }
}