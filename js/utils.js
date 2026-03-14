// ==========================================
// UTILITY FUNCTIONS
// ==========================================

/**
 * Safe wrapper for lucide.createIcons()
 */
function safeCreateIcons() {
    try {
        if (typeof lucide !== 'undefined' && lucide.createIcons) {
            lucide.createIcons();
        }
    } catch (e) {
        console.warn('Lucide icons not yet loaded:', e);
    }
}

/**
 * Initialize mode toggle handlers
 */
function initializeModeToggle() {
    document.getElementById('mode-interactive').onclick = () => {
        state.isInteractive = true;
        document.getElementById('mode-interactive').classList.add('bg-indigo-600', 'text-white');
        document.getElementById('mode-interactive').classList.remove('text-slate-600');
        document.getElementById('mode-noninteractive').classList.remove('bg-indigo-600', 'text-white');
        document.getElementById('mode-noninteractive').classList.add('text-slate-600');
    };

    document.getElementById('mode-noninteractive').onclick = () => {
        state.isInteractive = false;
        document.getElementById('mode-noninteractive').classList.add('bg-indigo-600', 'text-white');
        document.getElementById('mode-noninteractive').classList.remove('text-slate-600');
        document.getElementById('mode-interactive').classList.remove('bg-indigo-600', 'text-white');
        document.getElementById('mode-interactive').classList.add('text-slate-600');
    };
}

// ==========================================
// WITHIN-SUBJECT STUDY FLOW
// ==========================================

function _phaseId(proofId, interactive) {
    const p = String(proofId || '').toUpperCase();
    return `${p}_${interactive ? 'interactive' : 'regular'}`;
}

function makeStudyPhase({ proofId, interactive }) {
    const p = String(proofId || '').toUpperCase();
    const isInteractive = !!interactive;
    return {
        id: _phaseId(p, isInteractive),
        proofId: p,
        interactive: isInteractive,
    };
}

// Four counterbalanced modes = (A→C vs C→A) × (which proof is Interactive vs Regular)
const STUDY_MODES = {
    1: [makeStudyPhase({ proofId: 'A', interactive: true }), makeStudyPhase({ proofId: 'C', interactive: false })],
    2: [makeStudyPhase({ proofId: 'A', interactive: false }), makeStudyPhase({ proofId: 'C', interactive: true })],
    3: [makeStudyPhase({ proofId: 'C', interactive: true }), makeStudyPhase({ proofId: 'A', interactive: false })],
    4: [makeStudyPhase({ proofId: 'C', interactive: false }), makeStudyPhase({ proofId: 'A', interactive: true })],
};

/**
 * Wire dataset modal: open on [data-role="dataset-link"], close on [data-close="dataset-modal"], lazy-load CSV into #dataset-table.
 */
function _wireDatasetModal(containerEl) {
    const modal = document.getElementById('dataset-modal');
    if (!modal) return;
    const openers = containerEl.querySelectorAll('[data-role="dataset-link"]');
    openers.forEach((node) => {
        node.onclick = () => modal.classList.remove('hidden');
    });
    const closers = modal.querySelectorAll('[data-close="dataset-modal"]');
    closers.forEach((btn) => {
        btn.onclick = () => modal.classList.add('hidden');
    });
    const tableEl = document.getElementById('dataset-table');
    let loaded = false;
    const loadCsvPreview = async () => {
        if (loaded || !tableEl) return;
        loaded = true;
        try {
            const resp = await fetch('data/animals.csv');
            const text = await resp.text();
            const lines = text.trim().split(/\r?\n/);
            if (!lines.length) {
                tableEl.textContent = 'Dataset is empty.';
                return;
            }
            const maxRows = 12;
            const rows = lines.slice(0, maxRows).map((line) => line.split(','));
            const header = rows[0];
            const body = rows.slice(1);
            const escape = (s) =>
                String(s)
                    .replace(/&/g, '&amp;')
                    .replace(/</g, '&lt;')
                    .replace(/>/g, '&gt;');
            let html = '<table class="min-w-full border-collapse"><thead><tr>';
            header.forEach((h) => {
                html += `<th class="border-b border-slate-300 px-2 py-1 text-left font-semibold bg-slate-50">${escape(h)}</th>`;
            });
            html += '</tr></thead><tbody>';
            body.forEach((cols) => {
                html += '<tr>';
                cols.forEach((c) => {
                    html += `<td class="border-b border-slate-200 px-2 py-1 whitespace-nowrap">${escape(c)}</td>`;
                });
                html += '</tr>';
            });
            html += '</tbody></table>';
            if (lines.length > maxRows) {
                html += `<div class="mt-1 text-[10px] text-slate-500">Showing first ${maxRows - 1} rows of ${lines.length - 1} animals.</div>`;
            }
            tableEl.innerHTML = html;
        } catch (e) {
            tableEl.textContent = `Failed to load dataset: ${e}`;
        }
    };
    openers.forEach((node) => {
        node.addEventListener('click', loadCsvPreview, { once: true });
    });
}

function _renderMaterialForProof(proofId) {
    const el = document.getElementById('material-content');
    if (!el) return;

    if (proofId === 'C') {
        // Left pane: intro + 12 learning material slides (Linear Regression) + dataset modal.
        const slidePaths = Array.from({ length: 12 }, (_, i) => `img/learning-c/slide${i + 1}.png`);
        el.innerHTML = `
            <div class="space-y-6">
                <h3 class="font-bold text-lg text-slate-900 mb-2">Learning Material (C)</h3>
                <p class="text-sm text-slate-700 leading-relaxed">
                    Now please learn linear regression based on the slides below. The
                    <span class="underline text-indigo-600 hover:text-indigo-800 cursor-pointer" data-role="dataset-link">animal table</span>
                    is the same as in A: each row is one animal, with columns such as
                    <span class="font-mono">Name</span>, <span class="font-mono">Species</span>, <span class="font-mono">Sex</span>,
                    <span class="font-mono">Age_years</span>, <span class="font-mono">Fixed</span>, <span class="font-mono">Legs</span>,
                    <span class="font-mono">Weight_lbs</span>, and <span class="font-mono">Time_to_Adoption_weeks</span>.
                </p>
                ${slidePaths.map((src, idx) => `
                    <div class="rounded-lg border border-slate-200 overflow-hidden bg-white shadow-sm">
                        <img src="${src}" alt="Slide ${idx + 1}" class="w-full max-w-full min-h-[380px] max-h-[720px] object-contain" loading="lazy">
                    </div>
                `).join('')}
                <div
                    id="dataset-modal"
                    class="fixed inset-0 bg-slate-900/40 flex items-center justify-center z-50 hidden"
                >
                    <div class="bg-white rounded-xl shadow-xl border border-slate-200 max-w-2xl w-[90%] max-h-[80vh] flex flex-col">
                        <div class="flex items-center justify-between px-4 py-2 border-b border-slate-200 bg-slate-50 rounded-t-xl">
                            <div class="text-xs font-semibold text-slate-800">Animals Dataset Preview</div>
                            <button type="button" class="text-slate-500 hover:text-slate-800 text-xs font-semibold" data-close="dataset-modal">Close</button>
                        </div>
                        <div class="p-3 flex-1 overflow-hidden">
                            <div id="dataset-table" class="w-full h-full border border-slate-200 rounded-lg bg-white text-[11px] overflow-auto p-2 font-mono text-slate-800">Loading dataset...</div>
                        </div>
                    </div>
                </div>
            </div>
        `;
        _wireDatasetModal(el);
    } else {
        // For Proof A, replace learning material with a guided coding worksheet on a white background.
        el.innerHTML = `
            <div class="space-y-4 text-xs text-slate-700">
                <h3 class="font-bold text-lg text-slate-900 mb-2">Learning Material (A)</h3>
                <div class="flex flex-col gap-1">
                    <h4 class="font-bold text-sm text-slate-900">Data Investigation: Animals at the Shelter</h4>
                    <p class="text-[11px] text-slate-700">
                        We will work with an
                        <span class="underline text-indigo-600 hover:text-indigo-800 cursor-pointer" data-role="dataset-link">animal data</span>
                        set from a shelter.
                        Each row is one animal, with columns such as
                        <span class="font-mono">Name</span>, <span class="font-mono">Species</span>, <span class="font-mono">Sex</span>,
                        <span class="font-mono">Age_years</span>, <span class="font-mono">Fixed</span>, <span class="font-mono">Legs</span>,
                        <span class="font-mono">Weight_lbs</span>, and <span class="font-mono">Time_to_Adoption_weeks</span>.
                        This table has already been loaded into the coding workspace as
                        <span class="font-mono text-emerald-700">df</span>. Explore it with code to answer the questions below.
                    </p>
                </div>

                <div class="border border-slate-200 rounded-lg bg-white p-3 space-y-2">
                    <div class="flex items-center gap-2">
                        <span class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-amber-100 text-amber-700 text-xs font-bold">1</span>
                        <span class="font-semibold text-xs text-slate-800">Ask Questions</span>
                    </div>
                    <p class="text-[11px] text-slate-700 mb-1">What question do you have?</p>
                    <p class="text-[11px] text-slate-500 italic">e.g. How big of a factor is age in determining adoption time?</p>
                </div>

                <div class="border border-slate-200 rounded-lg bg-white p-3 space-y-2">
                    <div class="flex items-center gap-2">
                        <span class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-sky-100 text-sky-700 text-xs font-bold">2</span>
                        <span class="font-semibold text-xs text-slate-800">
                            Consider
                            <span class="underline text-indigo-600 hover:text-indigo-800 cursor-pointer" data-role="dataset-link">Data</span>
                        </span>
                    </div>
                    <div>
                        <p class="text-[11px] text-slate-700 mb-0.5">Which rows should we investigate?</p>
                        <p class="text-[11px] text-slate-500 italic mb-1">e.g. all animals at the shelter</p>
                        <div class="code-cell border border-slate-200 rounded-lg bg-slate-50 p-2.5 mt-1">
                            <div class="flex items-center justify-between mb-1.5">
                                <span class="text-[10px] font-semibold uppercase tracking-wider text-slate-500">Python (rows)</span>
                                <button
                                    type="button"
                                    class="run-code-btn inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-semibold bg-emerald-500 text-slate-900 hover:bg-emerald-400 active:scale-95 shadow-sm"
                                >
                                    <i data-lucide="play" class="w-3 h-3"></i>
                                    Run
                                </button>
                            </div>
                            <textarea
                                class="code-editor w-full h-24 text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1.5 resize-y focus:outline-none focus:ring-2 focus:ring-emerald-500"
                                spellcheck="false"
                            >import pandas as pd

# df is preloaded from data/animals.csv

# e.g. select only cats and fixed dogs
# rows = df[(df["Species"] == "cat") | ((df["Species"] == "dog") & (df["Fixed"] == True))]

# e.g. select all animals (whole table)
# rows = df

rows = df  # TODO: change this to the subset you want
result = rows.head()
print(result)</textarea>
                            <div class="mt-1.5">
                                <div class="text-[10px] font-semibold text-slate-500 mb-0.5">Output</div>
                                <pre class="code-output w-full min-h-[2.5rem] max-h-32 overflow-auto text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1 whitespace-pre-wrap"></pre>
                            </div>
                        </div>
                    </div>
                    <div>
                        <p class="text-[11px] text-slate-700 mb-0.5">What columns do we need?</p>
                        <p class="text-[11px] text-slate-500 italic mb-1">e.g. name, age, and time to adoption (weeks)</p>
                        <div class="code-cell border border-slate-200 rounded-lg bg-slate-50 p-2.5 mt-1">
                            <div class="flex items-center justify-between mb-1.5">
                                <span class="text-[10px] font-semibold uppercase tracking-wider text-slate-500">Python (columns)</span>
                                <button
                                    type="button"
                                    class="run-code-btn inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-semibold bg-emerald-500 text-slate-900 hover:bg-emerald-400 active:scale-95 shadow-sm"
                                >
                                    <i data-lucide="play" class="w-3 h-3"></i>
                                    Run
                                </button>
                            </div>
                            <textarea
                                class="code-editor w-full h-24 text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1.5 resize-y focus:outline-none focus:ring-2 focus:ring-emerald-500"
                                spellcheck="false"
                            >import pandas as pd

# We try to reuse rows if it already exists from the previous cell.
try:
    rows
except NameError:
    # Fallback: start from the full dataframe.
    rows = df

# e.g. keep name, age, and time to adoption (weeks)
# columns = ["Name", "Age_years", "Time_to_Adoption_weeks"]

columns = ["Name", "Age_years", "Time_to_Adoption_weeks"]  # TODO: adjust if needed

result = rows[columns].head()
print(result)</textarea>
                            <div class="mt-1.5">
                                <div class="text-[10px] font-semibold text-slate-500 mb-0.5">Output</div>
                                <pre class="code-output w-full min-h-[2.5rem] max-h-32 overflow-auto text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1 whitespace-pre-wrap"></pre>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="border border-slate-200 rounded-lg bg-white p-3 space-y-2">
                    <div class="flex items-center gap-2">
                        <span class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-emerald-100 text-emerald-700 text-xs font-bold">3</span>
                        <span class="font-semibold text-xs text-slate-800">
                            Analyze
                            <span class="underline text-indigo-600 hover:text-indigo-800 cursor-pointer" data-role="dataset-link">Data</span>
                        </span>
                    </div>
                    <p class="text-[11px] text-slate-700 mb-1">
                        Write code that uses your <span class="font-mono">rows</span> and <span class="font-mono">columns</span>
                        choices to create the table or plot you want.
                    </p>
                    <div class="code-cell border border-slate-200 rounded-lg bg-slate-50 p-2.5">
                        <div class="flex items-center justify-between mb-1.5">
                            <span class="text-[10px] font-semibold uppercase tracking-wider text-slate-500">Python Code</span>
                            <button
                                type="button"
                                class="run-code-btn inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-semibold bg-emerald-500 text-slate-900 hover:bg-emerald-400 active:scale-95 shadow-sm"
                            >
                                <i data-lucide="play" class="w-3 h-3"></i>
                                Run
                            </button>
                        </div>
                        <textarea
                            class="code-editor w-full h-32 text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1.5 resize-y focus:outline-none focus:ring-2 focus:ring-emerald-500"
                            spellcheck="false"
                        >import pandas as pd

# Use the rows and columns you defined above.
# If you have not run those cells yet, you can still start from df directly.

try:
    table = rows[columns]
except NameError:
    # Fallback: use the full dataframe with a default set of columns
                table = df[["Name", "Age_years", "Time_to_Adoption_weeks"]]

result = table.head()
print(result)</textarea>
                        <div class="mt-1.5">
                            <div class="text-[10px] font-semibold text-slate-500 mb-0.5">Output</div>
                            <pre class="code-output w-full min-h-[2.5rem] max-h-40 overflow-auto text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1 whitespace-pre-wrap"></pre>
                        </div>
                    </div>
                </div>

                <div class="border border-slate-200 rounded-lg bg-white p-3 space-y-2">
                    <div class="flex items-center gap-2">
                        <span class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-violet-100 text-violet-700 text-xs font-bold">4</span>
                        <span class="font-semibold text-xs text-slate-800">
                            Interpret
                            <span class="underline text-indigo-600 hover:text-indigo-800 cursor-pointer" data-role="dataset-link">Data</span>
                        </span>
                    </div>
                    <p class="text-[11px] text-slate-700 mb-1">
                        Use your results to fill in this summary sentence:
                    </p>
                    <p class="text-[11px] text-slate-600 leading-relaxed border border-dashed border-slate-300 rounded-md px-2 py-1">
                        I performed a linear regression on a sample of <span class="italic text-slate-400">[dataset or subset]</span> and found a
                        <span class="italic text-slate-400">[weak / strong / moderate (R=...), positive / negative]</span> correlation between
                        <span class="italic text-slate-400">[x-axis]</span> and <span class="italic text-slate-400">[y-axis]</span>.
                        I would predict that a 1 <span class="italic text-slate-400">[x-axis units]</span> increase in
                        <span class="italic text-slate-400">[x-axis]</span> is associated with a
                        <span class="italic text-slate-400">[slope, y-units]</span> <span class="italic text-slate-400">[increase / decrease]</span> in
                        <span class="italic text-slate-400">[y-axis]</span>.
                    </p>
                    <p class="text-[11px] text-slate-500 italic">
                        After you run your analysis, use the numbers from your code (slope and correlation) to complete the brackets in this sentence.
                    </p>
                    <div class="code-cell border border-slate-200 rounded-lg bg-slate-50 p-2.5 mt-1">
                        <div class="flex items-center justify-between mb-1.5">
                            <span class="text-[10px] font-semibold uppercase tracking-wider text-slate-500">Python (interpretation helper)</span>
                            <button
                                type="button"
                                class="run-code-btn inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-semibold bg-emerald-500 text-slate-900 hover:bg-emerald-400 active:scale-95 shadow-sm"
                            >
                                <i data-lucide="play" class="w-3 h-3"></i>
                                Run
                            </button>
                        </div>
                        <textarea
                            class="code-editor w-full h-28 text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1.5 resize-y focus:outline-none focus:ring-2 focus:ring-emerald-500"
                            spellcheck="false"
                        >import pandas as pd

# Helper: compute correlation and slope between age and time to adoption.
try:
    rows
except NameError:
    rows = df

x = rows["Age_years"]
y = rows["Time_to_Adoption_weeks"]

R = x.corr(y)
cov = ((x - x.mean()) * (y - y.mean())).sum()
var_x = ((x - x.mean()) ** 2).sum()
slope = cov / var_x if var_x != 0 else float("nan")

print("Correlation R =", round(R, 3))
print("Slope (weeks per year of age) =", round(slope, 3))</textarea>
                        <div class="mt-1.5">
                            <div class="text-[10px] font-semibold text-slate-500 mb-0.5">Output</div>
                            <pre class="code-output w-full min-h-[2.5rem] max-h-32 overflow-auto text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1 whitespace-pre-wrap"></pre>
                            <p class="text-[11px] text-slate-400 italic mt-1" data-interpret-example></p>
                        </div>
                    </div>
                </div>

                <!-- Dataset modal -->
                <div
                    id="dataset-modal"
                    class="fixed inset-0 bg-slate-900/40 flex items-center justify-center z-50 hidden"
                >
                    <div class="bg-white rounded-xl shadow-xl border border-slate-200 max-w-2xl w-[90%] max-h-[80vh] flex flex-col">
                        <div class="flex items-center justify-between px-4 py-2 border-b border-slate-200 bg-slate-50 rounded-t-xl">
                            <div class="text-xs font-semibold text-slate-800">Animals Dataset Preview</div>
                            <button
                                type="button"
                                class="text-slate-500 hover:text-slate-800 text-xs font-semibold"
                                data-close="dataset-modal"
                            >
                                Close
                            </button>
                        </div>
                        <div class="p-3 flex-1 overflow-hidden">
                            <div id="dataset-table"
                                class="w-full h-full border border-slate-200 rounded-lg bg-white text-[11px] overflow-auto p-2 font-mono text-slate-800">
                                Loading dataset...
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
        try {
            if (typeof initializeCodingPanel === 'function') {
                initializeCodingPanel();
            }
            _wireDatasetModal(el);
        } catch (e) {
            console.warn('initializeCodingPanel in _renderMaterialForProof failed:', e);
        }
    }

    if (window.MathJax) MathJax.typesetPromise();
}

function _resetChatForNewPhase(proofId) {
    state.turnCounter = 0;
    state.currentQuestionIndex = 0;
    state.usedQuestions = new Set();
    updateProgress();

    const chat = document.getElementById('chat-container');
    if (chat) {
        const proofName = proofId === 'C' ? 'C' : 'A';
        chat.innerHTML = `
            <div class="flex gap-4 slide-in">
                <div class="w-10 h-10 bg-indigo-600 rounded-full flex-shrink-0 flex items-center justify-center mt-1 shadow-md text-white">
                    <i data-lucide="bot" class="w-6 h-6"></i>
                </div>
                <div class="bg-white p-5 rounded-2xl rounded-tl-none border border-slate-200 shadow-sm max-w-[85%] text-sm text-slate-700">
                    <p class="mb-2 font-bold text-indigo-700">Welcome to the Learning Tutor!</p>
                    <p class="mb-0">Please read <b>${proofName}</b> on the left, then ask questions below.</p>
                </div>
            </div>
        `;
    }
    safeCreateIcons();
}

function startStudyCondition(condition) {
    // condition: {id, proofId, interactive}
    state.currentConditionId = condition.id;
    state.currentProofId = condition.proofId;
    state.isInteractive = !!condition.interactive;

    // Views
    const studyView = document.getElementById('study-view');
    const chatView = document.getElementById('chat-view');
    const quizView = document.getElementById('quiz-view');
    if (studyView) studyView.classList.add('hidden');
    if (quizView) quizView.classList.add('hidden');
    if (chatView) chatView.classList.remove('hidden');

    // Reset submit button if previously hidden
    const submitBtn = document.getElementById('quiz-submit-btn');
    if (submitBtn) submitBtn.style.display = '';

    _renderMaterialForProof(state.currentProofId);
    _resetChatForNewPhase(state.currentProofId);
    initializeQuestions();

    // Restart timer for this condition
    if (typeof window.startQuizCountdown === 'function') {
        window.startQuizCountdown();
    }
}

function beginStudyWithMode(mode) {
    const m = parseInt(mode, 10);
    const seq = STUDY_MODES[m];
    if (!Array.isArray(seq) || seq.length !== 2) {
        console.warn('Unknown study mode:', mode);
        return;
    }
    state.studyMode = m;
    state.studySequence = seq;
    state.studyPhaseIndex = 0;

    // Persist the chosen mode + its concrete combination (proof order + interactive assignment).
    if (typeof logStudyStart === 'function') {
        logStudyStart({
            sessionId: state.sessionId,
            studyMode: state.studyMode,
            studySequence: state.studySequence,
        });
    }
    startStudyCondition(state.studySequence[0]);
}

// Expose for quiz.js
window.startStudyCondition = startStudyCondition;

function generateRandomSessionId() {
    try {
        if (crypto?.randomUUID) return crypto.randomUUID();
    } catch (_) {
        // ignore
    }
    // Fallback: timestamp + random
    const rand = Math.random().toString(16).slice(2);
    return `sid_${Date.now().toString(16)}_${rand}`;
}

function setSessionId(sessionId) {
    state.sessionId = sessionId;
    try {
        window.localStorage.setItem('SESSION_ID', sessionId);
    } catch (_) {
        // ignore
    }

    const btn = document.getElementById('regen-session-id');
    if (btn) {
        btn.title = `Session ID (primary key): ${sessionId}`;
    }
}

function initializeSessionId() {
    let existing = null;
    try {
        existing = window.localStorage.getItem('SESSION_ID');
    } catch (_) {
        // ignore
    }
    if (!existing) {
        existing = generateRandomSessionId();
    }
    setSessionId(existing);

    const btn = document.getElementById('regen-session-id');
    if (btn) {
        btn.onclick = () => {
            const next = generateRandomSessionId();
            // Reset turn counter for the new session id.
            state.turnCounter = 0;
            setSessionId(next);

            // UX feedback
            showToast();
        };
    }
}

function showToast() {
    const toast = document.getElementById('toast');
    if (!toast) return;
    toast.classList.remove('hidden');
    clearTimeout(showToast._t);
    showToast._t = setTimeout(() => {
        toast.classList.add('hidden');
    }, 1800);
}

// ==========================================
// QUIZ COUNTDOWN TIMER (15 minutes)
// ==========================================

const QUIZ_COUNTDOWN_MS = 15 * 60 * 1000;
let __quizCountdownInterval = null;
let __quizCountdownDeadline = null;

function _formatTimeMMSS(ms) {
    const totalSec = Math.max(0, Math.floor(ms / 1000));
    const mm = String(Math.floor(totalSec / 60)).padStart(2, '0');
    const ss = String(totalSec % 60).padStart(2, '0');
    return `${mm}:${ss}`;
}

function stopQuizCountdown() {
    if (__quizCountdownInterval) {
        clearInterval(__quizCountdownInterval);
        __quizCountdownInterval = null;
    }
    __quizCountdownDeadline = null;
}

function startQuizCountdown() {
    stopQuizCountdown();
    __quizCountdownDeadline = Date.now() + QUIZ_COUNTDOWN_MS;

    const tick = () => {
        // If user is already in quiz, stop ticking.
        const quizView = document.getElementById('quiz-view');
        if (quizView && !quizView.classList.contains('hidden')) {
            stopQuizCountdown();
            return;
        }

        const timerEl = document.getElementById('timer-display');
        const remaining = __quizCountdownDeadline - Date.now();

        if (timerEl) {
            timerEl.textContent = `Time: ${_formatTimeMMSS(remaining)}`;
        }

        if (remaining <= 0) {
            stopQuizCountdown();
            if (typeof showQuiz === 'function') {
                showQuiz();
            }
        }
    };

    tick();
    __quizCountdownInterval = setInterval(tick, 250);
}

// Expose for quiz navigation to stop the timer.
window.startQuizCountdown = startQuizCountdown;
window.stopQuizCountdown = stopQuizCountdown;

/**
 * Initialize application
 */
function initializeApp() {
    initializeModeToggle();
    initializeSessionId();

    // Export (save + print) self-explanation questions for Proof A/C.
    // These should not be shown in the participant UI.
    try {
        if (!window.__selfExplanationExported && typeof logSelfExplanationQuestions === 'function') {
            const proofA = (typeof PRESET_QUESTIONS_A !== 'undefined') ? PRESET_QUESTIONS_A : [];
            const proofC = (typeof PRESET_QUESTIONS_C !== 'undefined') ? PRESET_QUESTIONS_C : [];
            window.__selfExplanationExported = true;
            logSelfExplanationQuestions({
                sessionId: state?.sessionId || null,
                proofA,
                proofC,
            });
        }
    } catch (e) {
        console.warn('self-explanation export failed:', e);
    }

    // Study mode selection (4 counterbalanced modes)
    const m1 = document.getElementById('study-mode-1');
    const m2 = document.getElementById('study-mode-2');
    const m3 = document.getElementById('study-mode-3');
    const m4 = document.getElementById('study-mode-4');
    if (m1) m1.onclick = () => beginStudyWithMode(1);
    if (m2) m2.onclick = () => beginStudyWithMode(2);
    if (m3) m3.onclick = () => beginStudyWithMode(3);
    if (m4) m4.onclick = () => beginStudyWithMode(4);

    // Default to study selection view on load
    const studyView = document.getElementById('study-view');
    const chatView = document.getElementById('chat-view');
    const quizView = document.getElementById('quiz-view');
    if (studyView) studyView.classList.remove('hidden');
    if (chatView) chatView.classList.add('hidden');
    if (quizView) quizView.classList.add('hidden');

    // Show current A learning material in left pane on first load (replaces static placeholder)
    _renderMaterialForProof('A');

    // Setup user question form
    const form = document.getElementById('user-question-form');
    if (form) {
        form.addEventListener('submit', (e) => {
            e.preventDefault();
            const input = document.getElementById('user-question-input');
            if (input) {
                handleUserQuestion(input.value);
                input.value = '';
            }
        });
    }
    
    // Wait for lucide to load, then create icons
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            setTimeout(safeCreateIcons, 100);
        });
    } else {
        setTimeout(safeCreateIcons, 100);
    }
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeApp);
} else {
    initializeApp();
}

