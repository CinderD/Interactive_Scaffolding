// ==========================================
// COLAB-LIKE CODING CELLS FOR PROOF A
// ==========================================

async function runStudentCodeForCell(cellEl) {
    if (!cellEl) return;
    const editor = cellEl.querySelector('.code-editor');
    const output = cellEl.querySelector('.code-output');
    if (!editor || !output) return;

    const code = editor.value || '';
    output.textContent = 'Running...';

    try {
        const resp = await fetch(`${CONFIG.API_BASE_URL}/api/code/execute`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code }),
        });

        const data = await resp.json().catch(() => ({}));

        if (!resp.ok) {
            output.textContent = data.error || `Request failed with status ${resp.status}`;
            return;
        }

        if (data.error) {
            output.textContent = (data.stdout || '') + (data.error || '');
        } else {
            const pieces = [];
            if (data.stdout) {
                pieces.push(String(data.stdout));
            }
            if (data.resultRepr !== null && data.resultRepr !== undefined) {
                pieces.push(String(data.resultRepr));
            }
            output.textContent = pieces.join('\n').trim() || '(no output)';
        }

        // If this is the Interpret Data helper cell, show a filled-in example sentence.
        const exampleEl = cellEl.querySelector('[data-interpret-example]');
        if (exampleEl && !data.error) {
            exampleEl.textContent =
                'Result derived from the sample code to fill in the question: ' +
                'I performed a linear regression on a sample of animals at the shelter and found a ' +
                'moderate (R = .448), positive correlation between age and time to adoption. ' +
                'I would predict that a 1 year increase in age is associated with a .789 week increase in time to adoption.';
        }
    } catch (e) {
        output.textContent = `Error calling code API: ${e}`;
    }
}

function initializeCodingPanel() {
    const cells = document.querySelectorAll('.code-cell');
    cells.forEach((cell) => {
        const btn = cell.querySelector('.run-code-btn');
        if (!btn) return;
        btn.onclick = () => runStudentCodeForCell(cell);
    });
}

