// ==========================================
// COLAB-LIKE CODING CELLS FOR PROOF A
// ==========================================

async function runStudentCodeForCell(cellEl) {
    if (!cellEl) return;
    const editor = cellEl.querySelector('.code-editor');
    const output = cellEl.querySelector('.code-output');
    if (!editor || !output) return;

    const code = (editor._cm && typeof editor._cm.getValue === 'function')
        ? editor._cm.getValue()
        : (editor.value || '');
    output.textContent = 'Running...';

    try {
        const resp = await fetch(`${CONFIG.API_BASE_URL}/api/code/execute`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code, proofId: state?.currentProofId || 'A' }),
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

        // No auto-filled interpretation sentence: participants should write/derive conclusions themselves.
    } catch (e) {
        output.textContent = `Error calling code API: ${e}`;
    }
}

function initializeCodeEditors() {
    // Upgrade textareas to CodeMirror (if loaded).
    // Keep a reference on the underlying textarea so existing code paths still work.
    if (!window.CodeMirror) return;
    const editors = document.querySelectorAll('textarea.code-editor');
    editors.forEach((ta) => {
        if (ta._cm) return;
        const cm = window.CodeMirror.fromTextArea(ta, {
            mode: 'python',
            theme: 'material-darker',
            lineNumbers: true,
            indentUnit: 4,
            tabSize: 4,
            lineWrapping: true,
            viewportMargin: Infinity,
        });
        // Make it feel like an IDE: taller by default, still resizable via gutters/scroll.
        cm.setSize(null, Math.max(220, ta.offsetHeight || 220));
        ta._cm = cm;
    });
}

function initializeCodingPanel() {
    initializeCodeEditors();
    const cells = document.querySelectorAll('.code-cell');
    cells.forEach((cell) => {
        const btn = cell.querySelector('.run-code-btn');
        if (!btn) return;
        btn.onclick = () => runStudentCodeForCell(cell);
    });
}

