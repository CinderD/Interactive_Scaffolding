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

// Gate: minimum questions per task before entering quiz.
const MIN_QUESTIONS_PER_TASK = 3;
window.MIN_QUESTIONS_PER_TASK = MIN_QUESTIONS_PER_TASK;

// Eight counterbalanced modes with top-level intentionality grouping:
// - Intentional group: slides only (C + D), no data task
// - Unintentional group: data only (A + E), no slides task
// Within each group: counterbalance order and interactive assignment.
const STUDY_MODES = {
    // Intentional (slides only): C + D
    1: [makeStudyPhase({ proofId: 'C', interactive: true }), makeStudyPhase({ proofId: 'D', interactive: false })],
    2: [makeStudyPhase({ proofId: 'C', interactive: false }), makeStudyPhase({ proofId: 'D', interactive: true })],
    3: [makeStudyPhase({ proofId: 'D', interactive: true }), makeStudyPhase({ proofId: 'C', interactive: false })],
    4: [makeStudyPhase({ proofId: 'D', interactive: false }), makeStudyPhase({ proofId: 'C', interactive: true })],
    // Unintentional (data only): A + E
    5: [makeStudyPhase({ proofId: 'A', interactive: true }), makeStudyPhase({ proofId: 'E', interactive: false })],
    6: [makeStudyPhase({ proofId: 'A', interactive: false }), makeStudyPhase({ proofId: 'E', interactive: true })],
    7: [makeStudyPhase({ proofId: 'E', interactive: true }), makeStudyPhase({ proofId: 'A', interactive: false })],
    8: [makeStudyPhase({ proofId: 'E', interactive: false }), makeStudyPhase({ proofId: 'A', interactive: true })],
};

/**
 * Wire dataset modal: open on [data-role="dataset-link"], close on [data-close="dataset-modal"], lazy-load CSV into #dataset-table.
 */
function _wireDatasetModal(containerEl, opts) {
    const modal = document.getElementById('dataset-modal');
    if (!modal) return;
    const csvUrl = (opts && opts.csvUrl) ? String(opts.csvUrl) : 'data/animals.csv';
    const footerLabel = (opts && opts.footerLabel) ? String(opts.footerLabel) : 'animals';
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
            const resp = await fetch(csvUrl);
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
                html += `<div class="mt-1 text-[10px] text-slate-500">Showing first ${maxRows - 1} rows of ${lines.length - 1} ${footerLabel}.</div>`;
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
        // Left pane: intro + a curated subset of slides (Linear Regression) + dataset modal.
        // Keep slide numbers stable for referencing + logging.
        const slideNums = [1, 2, 6, 7, 8, 10, 11];
        const slidePaths = slideNums.map((n) => ({ n, src: `img/learning-c/slide${n}.png` }));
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
                ${slidePaths.map(({ src, n }) => `
                    <div class="rounded-lg border border-slate-200 overflow-hidden bg-white shadow-sm">
                        <img
                            src="${src}"
                            alt="Slide ${n}"
                            data-slide-index="${n}"
                            class="w-full max-w-full min-h-[380px] max-h-[720px] object-contain cursor-pointer hover:opacity-95"
                            loading="lazy"
                            title="Click to reference this slide in chat"
                        >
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
        _wireDatasetModal(el, { csvUrl: 'data/animals.csv', footerLabel: 'animals' });

        // Click-to-select slide for LLM reference
        try {
            const imgs = el.querySelectorAll('img[data-slide-index]');
            imgs.forEach((img) => {
                img.addEventListener('click', () => {
                    const idx = parseInt(img.getAttribute('data-slide-index') || '1', 10);
                    if (!Number.isFinite(idx)) return;
                    state.referenceSlide = idx;
                    if (!Array.isArray(state.referenceSlides)) state.referenceSlides = [];
                    state.referenceSlides = Array.from(new Set([...state.referenceSlides, idx])).sort((a, b) => a - b);
                    // Implicit reference mode; UI is hidden. Keep state consistent for API call.
                    state.referenceMode = state.referenceSlides.length ? 'slide' : 'general';
                    state.referenceUseImage = state.referenceSlides.length === 1;
                    _updateSlideReferenceChips();
                    // Log slide selection (research)
                    try {
                        if (typeof logEvent === 'function' && state?.sessionId) {
                            logEvent({
                                sessionId: state.sessionId,
                                eventType: 'slides_reference_change',
                                proofId: state?.currentProofId || null,
                                action: 'slide_click',
                                referenceMode: state.referenceMode,
                                referenceSlide: state.referenceSlide,
                                referenceSlides: Array.isArray(state.referenceSlides) ? state.referenceSlides : null,
                                referenceUseImage: state.referenceSlides.length === 1,
                            });
                        }
                    } catch (_) {
                        // ignore
                    }
                    // Visual highlight
                    imgs.forEach((x) => x.classList.remove('ring-4', 'ring-emerald-400'));
                    img.classList.add('ring-4', 'ring-emerald-400');
                });
            });
        } catch (e) {
            console.warn('wire slide click failed:', e);
        }

        // Enable selecting an excerpt from the intro paragraph (text-only; slides are images).
        try {
            _wireMaterialSelection(el);
        } catch (e) {
            console.warn('wire material selection failed:', e);
        }
    } else if (proofId === 'D') {
        // Left pane: self-contained learning slides (Histograms: Interpreting Shape).
        // Curated subset (7 slides): keep numbering stable for referencing + logging.
        const slideNums = [3, 4, 5, 6, 7, 8, 9];
        const slidePaths = slideNums.map((n) => ({ n, src: `img/learning-d/slide${n}.png` }));
        el.innerHTML = `
            <div class="space-y-6">
                <h3 class="font-bold text-lg text-slate-900 mb-2">Learning Material (D)</h3>
                <p class="text-sm text-slate-700 leading-relaxed">
                    Now please learn how to interpret histograms, especially how to describe and reason about <b>shape</b>
                    (symmetric vs skewed left/right), and how shape relates to measures like mean/median and variability.
                </p>
                ${slidePaths.map(({ src, n }) => `
                    <div class="rounded-lg border border-slate-200 overflow-hidden bg-white shadow-sm">
                        <img
                            src="${src}"
                            alt="Slide ${n}"
                            data-slide-index="${n}"
                            class="w-full max-w-full min-h-[380px] max-h-[720px] object-contain cursor-pointer hover:opacity-95"
                            loading="lazy"
                            title="Click to reference this slide in chat"
                        >
                    </div>
                `).join('')}
            </div>
        `;

        // Click-to-select slide for LLM reference
        try {
            const imgs = el.querySelectorAll('img[data-slide-index]');
            imgs.forEach((img) => {
                img.addEventListener('click', () => {
                    const idx = parseInt(img.getAttribute('data-slide-index') || '1', 10);
                    if (!Number.isFinite(idx)) return;
                    state.referenceSlide = idx;
                    if (!Array.isArray(state.referenceSlides)) state.referenceSlides = [];
                    state.referenceSlides = Array.from(new Set([...state.referenceSlides, idx])).sort((a, b) => a - b);
                    // Implicit reference mode; UI is hidden. Keep state consistent for API call.
                    state.referenceMode = state.referenceSlides.length ? 'slide' : 'general';
                    state.referenceUseImage = state.referenceSlides.length === 1;
                    _updateSlideReferenceChips();
                    // Log slide selection (research)
                    try {
                        if (typeof logEvent === 'function' && state?.sessionId) {
                            logEvent({
                                sessionId: state.sessionId,
                                eventType: 'slides_reference_change',
                                proofId: state?.currentProofId || null,
                                action: 'slide_click',
                                referenceMode: state.referenceMode,
                                referenceSlide: state.referenceSlide,
                                referenceSlides: Array.isArray(state.referenceSlides) ? state.referenceSlides : null,
                                referenceUseImage: state.referenceSlides.length === 1,
                            });
                        }
                    } catch (_) {
                        // ignore
                    }
                    // Visual highlight
                    imgs.forEach((x) => x.classList.remove('ring-4', 'ring-emerald-400'));
                    img.classList.add('ring-4', 'ring-emerald-400');
                });
            });
        } catch (e) {
            console.warn('wire slide click failed:', e);
        }

        // Allow excerpt selection from the intro paragraph (text-only; slides are images).
        try {
            _wireMaterialSelection(el);
        } catch (e) {
            console.warn('wire material selection failed:', e);
        }
    } else {
        // For Proof A/E, replace learning material with a guided coding worksheet on a white background.
        const isFood = (proofId === 'E');
        const title = isFood ? 'Learning Material (E)' : 'Learning Material (A)';
        const datasetLabel = isFood ? 'global food supply dataset' : 'animal data';
        const datasetLinkText = isFood ? 'food table' : 'animal data';
        const csvUrl = isFood ? 'data/food.csv' : 'data/animals.csv';
        const footerLabel = isFood ? 'countries' : 'animals';
        const dfNote = isFood ? '# df is preloaded from data/food.csv' : '# df is preloaded from data/animals.csv';
        const defaultColumns = isFood
            ? 'columns = ["Country", "agricultural land as percent of land area (2017)"]  # TODO: adjust if needed'
            : 'columns = ["Name", "Age_years", "Time_to_Adoption_weeks"]  # TODO: adjust if needed';
        const analyzeCode = isFood
            ? `import pandas as pd

# Use the rows and columns you defined above.
# If you have not run those cells yet, you can still start from df directly.

try:
    table = rows[columns]
except NameError:
    # Fallback: use the full dataframe with a default set of columns
    table = df[["Country", "agricultural land as percent of land area (2017)"]]

# Make a simple histogram table (binned counts)
col = table.columns[1]
# TODO: try a different numeric column by changing the selection above.
# Create bins (adjust if you want)
bins = [0,10,20,30,40,50,60,70,80,90,100]  # TODO: edit bin edges if needed
# Convert to numeric and drop missing (given)
x = pd.to_numeric(table[col], errors="coerce").dropna()

# TODO (write the 2 key lines):
# 1) binned = 
# 2) result = 
binned = None
result = None

if binned is None or result is None:
    print("TODO: Write the 2 lines that create binned and result, then re-run.")
else:
    print("Histogram for:", col)
    print(result)

    # Variability (key values for the question):
    # TODO (fill the RIGHT-HAND SIDE of each equation):
    min_val = None   # TODO: minimum of x
    max_val = None   # TODO: maximum of x
    iqr = None       # TODO: IQR of x (75th percentile - 25th percentile)
    spread = None    # TODO: range/spread of x (max - min)

    if min_val is None or max_val is None or iqr is None or spread is None:
        print("")
        print("TODO: Fill in min_val, max_val, iqr, and spread, then re-run.")
    else:
        print("")
        print("min =", float(min_val))
        print("max =", float(max_val))
        print("IQR =", float(iqr))
        print("range =", float(spread))`
            : `import pandas as pd

# Use the rows and columns you defined above.
# If you have not run those cells yet, you can still start from df directly.

try:
    table = rows[columns]
except NameError:
    # Fallback: use the full dataframe with a default set of columns
    table = df[["Name", "Age_years", "Time_to_Adoption_weeks"]]

# Goal: understand how age relates to time-to-adoption.
# TODO: (easy) change these to explore a different relationship
x_col = "Age_years"
y_col = "Time_to_Adoption_weeks"

x = pd.to_numeric(table[x_col], errors="coerce")
y = pd.to_numeric(table[y_col], errors="coerce")
xy = pd.concat([x, y], axis=1).dropna()

R = xy[x_col].corr(xy[y_col])
cov = ((xy[x_col] - xy[x_col].mean()) * (xy[y_col] - xy[y_col].mean())).sum()
var_x = ((xy[x_col] - xy[x_col].mean()) ** 2).sum()
slope = cov / var_x if var_x != 0 else float("nan")

print("Using columns:", x_col, "vs", y_col)
print("Correlation R =", round(R, 3))
print("Slope =", round(slope, 3), "(units of Y per 1 unit of X)")
# TODO: interpret the direction/strength in 1 short sentence in Step 4`;

        const helperCode = isFood
            ? `import pandas as pd

# Helper: summarize a numeric column (center + spread) to support histogram interpretation.
try:
    rows
except NameError:
    rows = df

# TODO 1: pick a numeric column to study (copy the exact column name from the table)
col = ""  # e.g., "agricultural land as percent of land area (2017)"

if not col.strip():
    print("TODO: Set col to a numeric column name, then re-run.")
    print("Hint: try: agricultural land as percent of land area (2017)")
else:
    x = pd.to_numeric(rows[col], errors="coerce").dropna()

    print("Column:", col)
    print("count =", len(x))
    print("min =", float(x.min()))
    print("median =", float(x.median()))
    print("mean =", float(x.mean()))
    print("max =", float(x.max()))
    print("IQR =", float(x.quantile(0.75) - x.quantile(0.25)))`
            : `import pandas as pd

# Helper: compute correlation and slope between two numeric columns.
try:
    rows
except NameError:
    rows = df

# TODO 1: set the X column name (copy exact column name)
x_col = ""  # e.g., "Age_years"
# TODO 2: set the Y column name
y_col = ""  # e.g., "Time_to_Adoption_weeks"

if not x_col.strip() or not y_col.strip():
    print("TODO: Set x_col and y_col (exact column names), then re-run.")
    # Note: example names below are intentionally WRONG — you must replace them with real column names.
    print("Example: x_col='Age_yrs', y_col='Adoption_time_weeks'")
else:
    # Prep: turn the chosen columns into a clean numeric 2-column table.
    x = pd.to_numeric(rows[x_col], errors="coerce")
    y = pd.to_numeric(rows[y_col], errors="coerce")
    xy = pd.concat([x, y], axis=1).dropna()

    # TODO (key math, write the RIGHT-HAND SIDE of each equation):
    R = None      # TODO: replace None with the expression for correlation
    cov = None    # TODO: replace None with the expression for covariance numerator
    var_x = None  # TODO: replace None with the expression for variance of X numerator
    slope = None  # TODO: replace None with the expression for slope (handle divide-by-zero)

    if R is None or cov is None or var_x is None or slope is None:
        print("TODO: Fill in the right-hand side for R, cov, var_x, and slope, then re-run.")
    else:
        print("Correlation R =", round(R, 3))
        print("Slope =", round(slope, 3), "(units of Y per 1 unit of X)")`;

        // For Proof A, replace learning material with a guided coding worksheet on a white background.
        el.innerHTML = `
            <div class="space-y-4 text-xs text-slate-700">
                <h3 class="font-bold text-lg text-slate-900 mb-2">${title}</h3>
                <div class="flex flex-col gap-1">
                    <h4 class="font-bold text-sm text-slate-900">${isFood ? 'Data Cycle: Quantitative Distributions (Global Food Supply) — Histograms' : 'Data Investigation: Animals at the Shelter'}</h4>
                    <p class="text-[11px] text-slate-700">
                        We will work with a
                        <span class="underline text-indigo-600 hover:text-indigo-800 cursor-pointer" data-role="dataset-link">${datasetLinkText}</span>.
                        This table has already been loaded into the coding workspace as
                        <span class="font-mono text-emerald-700">df</span>. Explore it with code to answer the questions below.
                    </p>
                    <div class="mt-1 text-[11px] text-slate-500">
                        Tip: highlight any text (including code) and click <b>Use selection</b> to send it to the tutor as context.
                    </div>
                </div>

                <div class="border border-slate-200 rounded-lg bg-white p-3 space-y-2">
                    <div class="flex items-center gap-2">
                        <span class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-amber-100 text-amber-700 text-xs font-bold">1</span>
                        <span class="font-semibold text-xs text-slate-800">Goal</span>
                    </div>
                    <div class="text-[11px] text-slate-700">
                        <div class="font-semibold text-slate-800">Question</div>
                        <div class="mt-0.5">
                            ${isFood
                                ? 'How much variability is there in percent of land used for agriculture?'
                                : 'How does an animal’s age relate to how long it takes to be adopted?'}
                        </div>
                        <div class="text-[11px] text-slate-500 mt-1">
                            Use the code outputs below as evidence, then fill in the short blanks.
                        </div>
                    </div>
                </div>

                <div class="border border-slate-200 rounded-lg bg-white p-3 space-y-2">
                    <div class="flex items-center gap-2">
                        <span class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-sky-100 text-sky-700 text-xs font-bold">2</span>
                        <span class="font-semibold text-xs text-slate-800">Pick columns</span>
                    </div>
                    <div>
                        <p class="text-[11px] text-slate-700 mb-0.5">
                            Pick the column(s) you need as <span class="font-mono">columns</span>. For this case, you can directly run the code to see the results.
                        </p>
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
                                class="code-editor w-full h-44 text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1.5 resize-y focus:outline-none focus:ring-2 focus:ring-emerald-500"
                                spellcheck="false"
                            >import pandas as pd

${defaultColumns}

# Print as CSV to avoid weird line-wrapping alignment in narrow outputs.
print(df[columns].head().to_csv(index=False))</textarea>
                            <div class="mt-1.5">
                                <div class="text-[10px] font-semibold text-slate-500 mb-0.5">Output</div>
                                <pre class="code-output w-full min-h-[2.5rem] max-h-32 overflow-auto text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1 whitespace-pre-wrap"></pre>
                            </div>
                        </div>
                    </div>
                </div>

                ${isFood ? `
                    <div class="border border-slate-200 rounded-lg bg-white p-3 space-y-2">
                        <div class="flex items-center gap-2">
                            <span class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-emerald-100 text-emerald-700 text-xs font-bold">3</span>
                            <span class="font-semibold text-xs text-slate-800">Analyze</span>
                        </div>
                        <p class="text-[11px] text-slate-700 mb-1">
                            Run code to produce the key evidence you need for your answer.
                        </p>
                        <div class="grid grid-cols-1 md:grid-cols-2 gap-2 pt-1">
                            <div class="md:col-span-2 text-[11px] text-slate-500 italic">
                                After you run the code, copy these from your output (they answer the variability question directly).
                            </div>
                            <div>
                                <label class="block text-[11px] font-semibold text-slate-700 mb-1">min</label>
                                <input data-response-prompt="food_min" class="w-full px-2 py-1.5 rounded border border-slate-300 bg-white text-slate-900 text-[11px] focus:outline-none focus:ring-2 focus:ring-emerald-500" placeholder="Copy min from your output" />
                            </div>
                            <div>
                                <label class="block text-[11px] font-semibold text-slate-700 mb-1">max</label>
                                <input data-response-prompt="food_max" class="w-full px-2 py-1.5 rounded border border-slate-300 bg-white text-slate-900 text-[11px] focus:outline-none focus:ring-2 focus:ring-emerald-500" placeholder="Copy max from your output" />
                            </div>
                            <div>
                                <label class="block text-[11px] font-semibold text-slate-700 mb-1">IQR</label>
                                <input data-response-prompt="food_iqr" class="w-full px-2 py-1.5 rounded border border-slate-300 bg-white text-slate-900 text-[11px] focus:outline-none focus:ring-2 focus:ring-emerald-500" placeholder="Copy IQR from your output" />
                            </div>
                            <div>
                                <label class="block text-[11px] font-semibold text-slate-700 mb-1">range</label>
                                <input data-response-prompt="food_range" class="w-full px-2 py-1.5 rounded border border-slate-300 bg-white text-slate-900 text-[11px] focus:outline-none focus:ring-2 focus:ring-emerald-500" placeholder="Copy range from your output" />
                            </div>
                        </div>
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
                                class="code-editor w-full h-56 text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1.5 resize-y focus:outline-none focus:ring-2 focus:ring-emerald-500"
                                spellcheck="false"
                            >${analyzeCode}</textarea>
                            <div class="mt-1.5">
                                <div class="text-[10px] font-semibold text-slate-500 mb-0.5">Output</div>
                                <pre class="code-output w-full min-h-[2.5rem] max-h-40 overflow-auto text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1 whitespace-pre-wrap"></pre>
                            </div>
                        </div>
                    </div>
                ` : ``}

                ${isFood ? `` : `
                    <div class="border border-slate-200 rounded-lg bg-white p-3 space-y-2">
                        <div class="flex items-center gap-2">
                            <span class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-violet-100 text-violet-700 text-xs font-bold">3</span>
                            <span class="font-semibold text-xs text-slate-800">Interpret (fill in)</span>
                        </div>
                        <p class="text-[11px] text-slate-500 italic">
                            Fill in short blanks below. 
                        </p>
                        <div class="grid grid-cols-1 md:grid-cols-2 gap-2">
                            <div>
                                <label class="block text-[11px] font-semibold text-slate-700 mb-1">Correlation (R)</label>
                                <input data-response-prompt="animals_r" class="w-full px-2 py-1.5 rounded border border-slate-300 bg-white text-slate-900 text-[11px] focus:outline-none focus:ring-2 focus:ring-emerald-500" placeholder="Copy R from your output (a number between -1 and 1)" />
                            </div>
                            <div>
                                <label class="block text-[11px] font-semibold text-slate-700 mb-1">Covariance numerator (cov)</label>
                                <input data-response-prompt="animals_cov" class="w-full px-2 py-1.5 rounded border border-slate-300 bg-white text-slate-900 text-[11px] focus:outline-none focus:ring-2 focus:ring-emerald-500" placeholder="Copy cov from your output" />
                            </div>
                            <div>
                                <label class="block text-[11px] font-semibold text-slate-700 mb-1">Variance numerator of X (var_x)</label>
                                <input data-response-prompt="animals_var_x" class="w-full px-2 py-1.5 rounded border border-slate-300 bg-white text-slate-900 text-[11px] focus:outline-none focus:ring-2 focus:ring-emerald-500" placeholder="Copy var_x from your output" />
                            </div>
                            <div>
                                <label class="block text-[11px] font-semibold text-slate-700 mb-1">Slope</label>
                                <input data-response-prompt="animals_slope" class="w-full px-2 py-1.5 rounded border border-slate-300 bg-white text-slate-900 text-[11px] focus:outline-none focus:ring-2 focus:ring-emerald-500" placeholder="Copy slope from your output (include units: Y per 1 unit of X)" />
                            </div>
                        </div>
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
                                class="code-editor w-full h-56 text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1.5 resize-y focus:outline-none focus:ring-2 focus:ring-emerald-500"
                                spellcheck="false"
                            >${helperCode}</textarea>
                            <div class="mt-1.5">
                                <div class="text-[10px] font-semibold text-slate-500 mb-0.5">Output</div>
                                <pre class="code-output w-full min-h-[2.5rem] max-h-32 overflow-auto text-[11px] font-mono bg-white text-slate-900 rounded border border-slate-300 px-2 py-1 whitespace-pre-wrap"></pre>
                            </div>
                        </div>
                    </div>
                `}

                <!-- Dataset modal -->
                <div
                    id="dataset-modal"
                    class="fixed inset-0 bg-slate-900/40 flex items-center justify-center z-50 hidden"
                >
                    <div class="bg-white rounded-xl shadow-xl border border-slate-200 max-w-2xl w-[90%] max-h-[80vh] flex flex-col">
                        <div class="flex items-center justify-between px-4 py-2 border-b border-slate-200 bg-slate-50 rounded-t-xl">
                            <div class="text-xs font-semibold text-slate-800">${isFood ? 'Food Dataset Preview' : 'Animals Dataset Preview'}</div>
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
            _wireDatasetModal(el, { csvUrl, footerLabel });
        } catch (e) {
            console.warn('initializeCodingPanel in _renderMaterialForProof failed:', e);
        }

        try {
            _wireMaterialSelection(el);
        } catch (e) {
            console.warn('wire material selection failed:', e);
        }
        try {
            _wireDataTaskResponses(el);
        } catch (e) {
            console.warn('wire data task responses failed:', e);
        }
    }

    if (window.MathJax) MathJax.typesetPromise();
}

function _wireMaterialSelection(rootEl) {
    const host = rootEl || document.getElementById('material-content');
    if (!host) return;
    // Avoid double-wiring
    if (host.dataset.materialSelectWired === '1') return;
    host.dataset.materialSelectWired = '1';

    // Create a lightweight floating button inside the material pane.
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.textContent = 'Use selection';
    btn.className = 'hidden fixed z-[60] px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-emerald-600 text-white shadow-md hover:bg-emerald-700 active:scale-95';
    document.body.appendChild(btn);

    const hide = () => {
        btn.classList.add('hidden');
    };

    const showAt = (x, y) => {
        btn.style.left = `${Math.min(window.innerWidth - 140, Math.max(8, x))}px`;
        btn.style.top = `${Math.min(window.innerHeight - 44, Math.max(8, y))}px`;
        btn.classList.remove('hidden');
    };

    const getSelectionText = () => {
        const sel = window.getSelection ? window.getSelection() : null;
        if (!sel || sel.rangeCount === 0) return '';
        const text = String(sel.toString() || '').trim();
        if (!text) return '';
        // Only accept selections within the learning material pane
        try {
            const r = sel.getRangeAt(0);
            const container = r.commonAncestorContainer?.nodeType === 1 ? r.commonAncestorContainer : r.commonAncestorContainer?.parentElement;
            if (!container || !host.contains(container)) return '';
        } catch {
            // ignore
        }
        return text;
    };

    const onMaybeShow = (ev) => {
        const text = getSelectionText();
        if (!text || text.length < 8) {
            hide();
            return;
        }
        const x = (ev && typeof ev.clientX === 'number') ? ev.clientX : (window.innerWidth / 2);
        const y = (ev && typeof ev.clientY === 'number') ? ev.clientY : (window.innerHeight / 2);
        showAt(x + 8, y + 8);
    };

    host.addEventListener('mouseup', onMaybeShow);
    host.addEventListener('keyup', onMaybeShow);
    document.addEventListener('scroll', hide, true);
    document.addEventListener('mousedown', (e) => {
        // Click outside: hide the button
        if (e.target !== btn) hide();
    });

    btn.addEventListener('click', () => {
        const text = getSelectionText();
        if (!text) {
            hide();
            return;
        }
        // Cap to prevent huge prompt injection
        const capped = text.replace(/\s+/g, ' ').trim().slice(0, 1200);
        if (!Array.isArray(state.materialSelections)) state.materialSelections = [];
        if (!state.materialSelections.includes(capped)) state.materialSelections.unshift(capped);
        _updateMaterialExcerptControls();
        // Log excerpt selection (research)
        try {
            if (typeof logEvent === 'function' && state?.sessionId) {
                logEvent({
                    sessionId: state.sessionId,
                    eventType: 'material_excerpt_change',
                    proofId: state?.currentProofId || null,
                    action: 'add',
                    excerptLen: capped.length,
                    excerptsCount: Array.isArray(state.materialSelections) ? state.materialSelections.length : null,
                });
            }
        } catch (_) {
            // ignore
        }
        hide();
    });
}

function _updateReferenceControls() {
    // Reference UI is intentionally hidden. Slide reference is implicit:
    // - user clicks slide(s) on the left to set state.referenceSlides
    // - request behavior is automatic in js/api.js (single slide => image; multi => OCR)
    return;
}

function _updateSlideReferenceChips() {
    const chips = document.getElementById('ref-slides-chips');
    const hint = document.getElementById('slide-reference-hint');
    const proofId = String(state?.currentProofId || 'A').toUpperCase();
    const isSlidesTask = (proofId === 'C' || proofId === 'D');
    if (hint) hint.classList.toggle('hidden', !isSlidesTask);
    if (!chips) return;
    if (!isSlidesTask) {
        chips.classList.add('hidden');
        chips.innerHTML = '';
        return;
    }

    const slideMax = (proofId === 'D') ? 9 : 12;
    const list = Array.isArray(state?.referenceSlides) ? state.referenceSlides : [];
    const cleaned = Array.from(new Set(list.map((x) => parseInt(String(x), 10)).filter((x) => x >= 1 && x <= slideMax))).sort((a, b) => a - b);
    state.referenceSlides = cleaned;

    if (!cleaned.length) {
        chips.classList.add('hidden');
        chips.innerHTML = '';
        return;
    }

    chips.classList.remove('hidden');
    chips.innerHTML = `
        <span class="text-slate-500 font-semibold mr-1">Referenced slides</span>
        ${cleaned.map((n) => `
            <span class="inline-flex items-center gap-1 px-2 py-1 rounded-full border border-slate-200 bg-white text-slate-700 text-[11px] font-semibold">
                Slide ${n}
                <button type="button" data-slide-remove="${n}" class="text-slate-400 hover:text-slate-700" title="Remove">×</button>
            </span>
        `).join('')}
    `;

    chips.querySelectorAll('button[data-slide-remove]').forEach((b) => {
        b.addEventListener('click', (e) => {
            const n = parseInt(b.getAttribute('data-slide-remove') || '0', 10);
            state.referenceSlides = (Array.isArray(state.referenceSlides) ? state.referenceSlides : []).filter((x) => x !== n);
            state.referenceMode = state.referenceSlides.length ? 'slide' : 'general';
            state.referenceUseImage = state.referenceSlides.length === 1;
            // Keep an active slide pointer if any remain
            if (state.referenceSlides.length) state.referenceSlide = state.referenceSlides[0];
            else state.referenceSlide = 1;

            _updateSlideReferenceChips();
            try {
                if (typeof logEvent === 'function' && state?.sessionId) {
                    logEvent({
                        sessionId: state.sessionId,
                        eventType: 'slides_reference_change',
                        proofId: state?.currentProofId || null,
                        action: 'remove_slide',
                        removed: n,
                        referenceMode: state.referenceMode,
                        referenceSlide: state.referenceSlide,
                        referenceSlides: Array.isArray(state.referenceSlides) ? state.referenceSlides : null,
                        referenceUseImage: state.referenceSlides.length === 1,
                    });
                }
            } catch (_) {
                // ignore
            }

            e.preventDefault();
            e.stopPropagation();
        });
    });
}

function _wireDataTaskResponses(rootEl) {
    const host = rootEl || document.getElementById('material-content');
    if (!host) return;
    const els = host.querySelectorAll('textarea[data-response-prompt], input[data-response-prompt]');
    if (!els || !els.length) return;

    const proofId = String(state?.currentProofId || 'A').toUpperCase();
    const phaseIndex = String(state?.studyPhaseIndex ?? 0);
    if (!state.dataTaskResponses || typeof state.dataTaskResponses !== 'object') state.dataTaskResponses = {};
    if (!state.dataTaskResponses[proofId] || typeof state.dataTaskResponses[proofId] !== 'object') state.dataTaskResponses[proofId] = {};
    if (!state.dataTaskResponses[proofId][phaseIndex] || typeof state.dataTaskResponses[proofId][phaseIndex] !== 'object') state.dataTaskResponses[proofId][phaseIndex] = {};

    const debouncers = new WeakMap();
    const normalize = (s) => String(s || '').replace(/\r\n/g, '\n').trim();
    const cap = (s) => normalize(s).slice(0, 2000);

    function logResponse({ promptId, text, reason }) {
        try {
            if (typeof logEvent !== 'function' || !state?.sessionId) return;
            logEvent({
                sessionId: state.sessionId,
                eventType: 'data_task_response',
                proofId,
                phaseIndex: state?.studyPhaseIndex ?? null,
                promptId,
                textLen: text.length,
                text,
                reason: reason || 'input',
            });
        } catch (_) {
            // ignore
        }
    }

    els.forEach((el) => {
        const promptId = String(el.getAttribute('data-response-prompt') || '').trim();
        if (!promptId) return;

        // Initialize from state cache
        const existing = state.dataTaskResponses?.[proofId]?.[phaseIndex]?.[promptId];
        if (typeof existing === 'string' && existing.trim() && !String(el.value || '').trim()) {
            el.value = existing;
        }

        const flush = (reason) => {
            const text = cap(el.value);
            state.dataTaskResponses[proofId][phaseIndex][promptId] = text;
            // Avoid spamming identical logs
            const last = String(el.dataset.lastLogged || '');
            if (text && text !== last) {
                el.dataset.lastLogged = text;
                logResponse({ promptId, text, reason });
            }
        };

        const onInput = () => {
            const prev = debouncers.get(el);
            if (prev) clearTimeout(prev);
            const t = setTimeout(() => flush('debounced_input'), 800);
            debouncers.set(el, t);
        };

        el.addEventListener('input', onInput);
        el.addEventListener('blur', () => flush('blur'));
    });
}

function _updateMaterialExcerptControls() {
    const host = document.getElementById('material-excerpt-controls');
    const preview = document.getElementById('material-excerpt-preview');
    const clearBtn = document.getElementById('material-excerpt-clear');
    const chips = document.getElementById('material-excerpt-chips');
    if (!host || !preview || !clearBtn || !chips) return;

    if (!Array.isArray(state.materialSelections)) state.materialSelections = [];
    // Back-compat: move legacy into list
    if (typeof state?.materialSelection === 'string' && state.materialSelection.trim()) {
        const legacy = state.materialSelection.trim();
        if (!state.materialSelections.includes(legacy)) state.materialSelections.unshift(legacy);
        state.materialSelection = null;
    }

    const list = state.materialSelections.map((s) => String(s || '').trim()).filter(Boolean);
    state.materialSelections = list;
    const has = list.length > 0;
    host.classList.toggle('hidden', !has);
    chips.classList.toggle('hidden', !has);
    if (!has) return;

    const compact0 = list[0].replace(/\s+/g, ' ').trim();
    preview.textContent = compact0.length > 220 ? (compact0.slice(0, 220) + '…') : compact0;

    // Render chips (up to 6)
    chips.innerHTML = '';
    const shown = list.slice(0, 6);
    chips.innerHTML = shown.map((s, idx) => `
        <span class="inline-flex items-center gap-2 px-2 py-1 rounded-full border border-slate-200 bg-white text-slate-700 text-[11px] font-semibold">
            Excerpt ${idx + 1}
            <button type="button" data-excerpt-remove="${idx}" class="text-slate-400 hover:text-slate-700" title="Remove">×</button>
        </span>
    `).join('') + (list.length > 6 ? `<span class="text-slate-500 text-[11px]">+${list.length - 6} more</span>` : '');

    chips.querySelectorAll('button[data-excerpt-remove]').forEach((b) => {
        b.addEventListener('click', () => {
            const idx = parseInt(b.getAttribute('data-excerpt-remove') || '0', 10);
            state.materialSelections = state.materialSelections.filter((_x, i) => i !== idx);
            _updateMaterialExcerptControls();
            // Log excerpt removal (research)
            try {
                if (typeof logEvent === 'function' && state?.sessionId) {
                    logEvent({
                        sessionId: state.sessionId,
                        eventType: 'material_excerpt_change',
                        proofId: state?.currentProofId || null,
                        action: 'remove',
                        removeIndex: idx,
                        excerptsCount: Array.isArray(state.materialSelections) ? state.materialSelections.length : null,
                    });
                }
            } catch (_) {
                // ignore
            }
        });
    });
}

function _resetChatForNewPhase(proofId) {
    state.turnCounter = 0;
    state.currentQuestionIndex = 0;
    state.usedQuestions = new Set();
    updateProgress();

    const chat = document.getElementById('chat-container');
    if (chat) {
        const proofName = String(proofId || 'A').toUpperCase();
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
    if (!state?.initialized || !state?.sessionId || !state?.prolificId) {
        const pv = document.getElementById('prolific-view');
        const sv = document.getElementById('study-view');
        const cv = document.getElementById('chat-view');
        const qv = document.getElementById('quiz-view');
        if (pv) pv.classList.remove('hidden');
        if (sv) sv.classList.add('hidden');
        if (cv) cv.classList.add('hidden');
        if (qv) qv.classList.add('hidden');
        return;
    }
    state.currentConditionId = condition.id;
    state.currentProofId = condition.proofId;
    state.isInteractive = !!condition.interactive;

    // From this point on, learning material is allowed to render.

    // Reset per-phase reference state to avoid carrying context across tasks
    try {
        state.referenceMode = 'general';
        state.referenceSlide = 1;
        state.referenceSlides = [];
        state.referenceUseImage = false;
        state.materialSelection = null;
        state.materialSelections = [];
        state.quizStartTsMs = null;
    } catch (_) {
        // ignore
    }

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
    _updateMoveToQuizCta();
    _resetChatForNewPhase(state.currentProofId);
    initializeQuestions();
    _updateReferenceControls();
    _updateMaterialExcerptControls();
    _updateSlideReferenceChips();
    _wireDataTaskResponses(document.getElementById('material-content'));

    // Timing proxy: phase start
    try {
        state.phaseStartTsMs = Date.now();
        state.firstLlmResponseTsMs = null;
        if (typeof logEvent === 'function' && state?.sessionId) {
            logEvent({
                sessionId: state.sessionId,
                eventType: 'phase_start',
                phaseStartTsMs: state.phaseStartTsMs,
            });
        }
    } catch (e) {
        // ignore
    }

    // Restart timer for this condition
    if (typeof window.startQuizCountdown === 'function') {
        window.startQuizCountdown();
    }
}

function _updateMoveToQuizCta() {
    const proofId = String(state?.currentProofId || 'A').toUpperCase();
    const isSlidesTask = (proofId === 'C' || proofId === 'D');
    const labelEl = document.getElementById('move-to-quiz-btn-label');
    const hintEl = document.getElementById('move-to-quiz-btn-hint');
    const btn = document.getElementById('move-to-quiz-btn');
    if (labelEl) {
        labelEl.textContent = isSlidesTask ? 'Finish learning and move to quiz' : 'Submit and move to quiz';
    }
    if (hintEl) {
        hintEl.textContent = isSlidesTask
            ? `After you finish reading the slides and ask at least ${MIN_QUESTIONS_PER_TASK} questions, click finish to start the quiz.`
            : `After you fill the blanks and ask at least ${MIN_QUESTIONS_PER_TASK} questions, click submit to start the quiz.`;
    }
    if (btn) {
        const enabled = !!(state?.initialized && state?.sessionId && state?.prolificId && state?.currentConditionId);
        btn.disabled = !enabled;
        btn.classList.toggle('opacity-50', !enabled);
        btn.classList.toggle('cursor-not-allowed', !enabled);
    }
}

function beginStudyWithMode(mode) {
    if (!state?.initialized || !state?.sessionId || !state?.prolificId) {
        const pv = document.getElementById('prolific-view');
        const sv = document.getElementById('study-view');
        const cv = document.getElementById('chat-view');
        const qv = document.getElementById('quiz-view');
        if (pv) pv.classList.remove('hidden');
        if (sv) sv.classList.add('hidden');
        if (cv) cv.classList.add('hidden');
        if (qv) qv.classList.add('hidden');
        return;
    }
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

// Wire reference controls (chat footer)
try {
    // Reference UI removed; nothing to wire here.
} catch (e) {
    // ignore
}

// Clear excerpt chip
try {
    const clearBtn = document.getElementById('material-excerpt-clear');
    if (clearBtn) {
        clearBtn.addEventListener('click', () => {
            state.materialSelection = null;
            state.materialSelections = [];
            _updateMaterialExcerptControls();
            try {
                if (typeof logEvent === 'function' && state?.sessionId) {
                    logEvent({
                        sessionId: state.sessionId,
                        eventType: 'material_excerpt_change',
                        proofId: state?.currentProofId || null,
                        action: 'clear',
                        excerptsCount: 0,
                    });
                }
            } catch (_) {
                // ignore
            }
        });
    }
} catch (_) {
    // ignore
}

function generateRandomSessionId() {
    try {
        if (crypto?.randomUUID) return crypto.randomUUID();
    } catch (_) {
        // ignore
    }
    // Fallback: RFC4122 v4 UUID using crypto.getRandomValues (strong randomness).
    try {
        if (crypto?.getRandomValues) {
            const bytes = new Uint8Array(16);
            crypto.getRandomValues(bytes);
            // Per RFC 4122 section 4.4
            bytes[6] = (bytes[6] & 0x0f) | 0x40; // version 4
            bytes[8] = (bytes[8] & 0x3f) | 0x80; // variant 10
            const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
            return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
        }
    } catch (_) {
        // ignore
    }
    // Last resort (should be rare): still avoid Math.random collisions by including time + counter.
    generateRandomSessionId.__ctr = (generateRandomSessionId.__ctr || 0) + 1;
    return `sid_${Date.now().toString(16)}_${generateRandomSessionId.__ctr}`;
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
    initializeProlificGate();

    // Export (save + print) self-explanation questions for Proof A/C.
    // These should not be shown in the participant UI.
    try {
        if (!window.__selfExplanationExported && typeof logSelfExplanationQuestions === 'function') {
            const proofA = (typeof PRESET_QUESTIONS_A !== 'undefined') ? PRESET_QUESTIONS_A : [];
            const proofC = (typeof PRESET_QUESTIONS_C !== 'undefined') ? PRESET_QUESTIONS_C : [];
            window.__selfExplanationExported = true;
            // Delay export until Prolific is initialized (sessionId present).
        }
    } catch (e) {
        console.warn('self-explanation export failed:', e);
    }

    // Study mode selection (4 counterbalanced modes)
    const m1 = document.getElementById('study-mode-1');
    const m2 = document.getElementById('study-mode-2');
    const m3 = document.getElementById('study-mode-3');
    const m4 = document.getElementById('study-mode-4');
    const m5 = document.getElementById('study-mode-5');
    const m6 = document.getElementById('study-mode-6');
    const m7 = document.getElementById('study-mode-7');
    const m8 = document.getElementById('study-mode-8');
    if (m1) m1.onclick = () => beginStudyWithMode(1);
    if (m2) m2.onclick = () => beginStudyWithMode(2);
    if (m3) m3.onclick = () => beginStudyWithMode(3);
    if (m4) m4.onclick = () => beginStudyWithMode(4);
    if (m5) m5.onclick = () => beginStudyWithMode(5);
    if (m6) m6.onclick = () => beginStudyWithMode(6);
    if (m7) m7.onclick = () => beginStudyWithMode(7);
    if (m8) m8.onclick = () => beginStudyWithMode(8);

    // Views are controlled by prolific gate on load.

    // Do not show learning content before a participant selects a mode.
    // We'll render the correct material once the first condition starts.
    _renderPreModePlaceholder();
    _updateMoveToQuizCta();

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

function _renderPreModePlaceholder() {
    const el = document.getElementById('material-content');
    if (!el) return;
    el.innerHTML = `
        <div class="space-y-3">
            <h3 class="font-bold text-lg text-slate-900">Ready to begin</h3>
            <p class="text-sm text-slate-700">
                Please select a <b>Mode</b> on the right to start the study.
                The learning material will appear here after you choose a mode.
            </p>
            <div class="text-xs text-slate-500">
                (This prevents confusion and ensures everyone starts with the same time budget.)
            </div>
        </div>
    `;
}

function initializeProlificGate() {
    const pv = document.getElementById('prolific-view');
    const sv = document.getElementById('study-view');
    const cv = document.getElementById('chat-view');
    const qv = document.getElementById('quiz-view');
    const input = document.getElementById('prolific-id-input');
    const btn = document.getElementById('prolific-init-btn');
    const status = document.getElementById('prolific-init-status');

    // Always show gate on refresh; prefill cached value if present.
    let cached = '';
    try { cached = window.localStorage.getItem('PROLIFIC_ID') || ''; } catch (_) {}
    if (input && cached) input.value = cached;

    state.initialized = false;
    state.prolificId = null;
    state.sessionId = null;

    if (pv) pv.classList.remove('hidden');
    if (sv) sv.classList.add('hidden');
    if (cv) cv.classList.add('hidden');
    if (qv) qv.classList.add('hidden');

    _updateMoveToQuizCta();

    const normalize = (s) => String(s || '').trim();
    const isValid = (s) => normalize(s).length >= 3;

    const update = () => {
        const ok = isValid(input?.value);
        if (btn) btn.disabled = !ok;
        if (status) status.textContent = ok ? '' : 'Please enter your Prolific ID to continue.';
    };
    if (input) input.addEventListener('input', update);
    update();

    if (btn) {
        btn.onclick = () => {
            const pid = normalize(input?.value);
            if (!isValid(pid)) return;

            try { window.localStorage.setItem('PROLIFIC_ID', pid); } catch (_) {}

            state.prolificId = pid;
            state.initialized = true;
            setSessionId(`prolific_${pid}`);

            _updateMoveToQuizCta();

            // Hidden export: self-explanation questions (best-effort, once)
            try {
                if (!window.__selfExplanationExported && typeof logSelfExplanationQuestions === 'function') {
                    const proofA = (typeof PRESET_QUESTIONS_A !== 'undefined') ? PRESET_QUESTIONS_A : [];
                    const proofC = (typeof PRESET_QUESTIONS_C !== 'undefined') ? PRESET_QUESTIONS_C : [];
                    window.__selfExplanationExported = true;
                    logSelfExplanationQuestions({
                        sessionId: state?.sessionId || null,
                        prolificId: state?.prolificId || null,
                        proofA,
                        proofC,
                    });
                }
            } catch (e) {
                console.warn('self-explanation export failed:', e);
            }

            if (pv) pv.classList.add('hidden');
            if (sv) sv.classList.remove('hidden');
            if (cv) cv.classList.add('hidden');
            if (qv) qv.classList.add('hidden');

            // Keep left pane empty until a mode is selected.
            state.currentConditionId = null;
            state.studyMode = null;
            state.studySequence = null;
            state.studyPhaseIndex = 0;
            _renderPreModePlaceholder();
            _updateMoveToQuizCta();

            if (status) status.textContent = `Initialized.`;
        };
    }
}

// ==========================================
// ATTENTION / VISIBILITY LOGGING (minimal-intrusion)
// ==========================================

(function setupAttentionLogging() {
    const attention = {
        isPageVisible: document.visibilityState !== 'hidden',
        isFocused: document.hasFocus ? document.hasFocus() : true,
        // per turnIndex
        turns: new Map(), // turnIndex -> { visibleMs, running, startTs, firstSeenTs }
        io: null,
        observed: new WeakSet(),
    };

    function now() { return Date.now(); }

    function canCount() {
        return attention.isPageVisible && attention.isFocused;
    }

    function ensureTurn(turnIndex) {
        const key = String(turnIndex);
        if (!attention.turns.has(key)) {
            attention.turns.set(key, { visibleMs: 0, running: false, startTs: null, firstSeenTs: null });
        }
        return attention.turns.get(key);
    }

    function startTurn(turnIndex) {
        if (!canCount()) return;
        const t = ensureTurn(turnIndex);
        if (t.running) return;
        t.running = true;
        t.startTs = now();
        if (!t.firstSeenTs) t.firstSeenTs = new Date().toISOString();
    }

    function stopTurn(turnIndex, reason) {
        const t = ensureTurn(turnIndex);
        if (!t.running || !t.startTs) return;
        const delta = Math.max(0, now() - t.startTs);
        t.visibleMs += delta;
        t.running = false;
        t.startTs = null;

        // Log increment when we have meaningful time
        if (delta >= 400 && typeof logEvent === 'function' && state?.sessionId) {
            logEvent({
                sessionId: state.sessionId,
                eventType: 'llm_response_attention',
                turnIndex: String(turnIndex),
                deltaVisibleMs: delta,
                totalVisibleMs: t.visibleMs,
                reason: reason || 'unknown',
                firstSeenTs: t.firstSeenTs,
            });
        }
    }

    function flushAll(reason) {
        for (const [turnIndex, t] of attention.turns.entries()) {
            if (t.running) stopTurn(turnIndex, reason || 'flush');
        }
    }

    function logVisibilityEvent(type) {
        if (typeof logEvent !== 'function' || !state?.sessionId) return;
        logEvent({
            sessionId: state.sessionId,
            eventType: 'page_visibility',
            visibilityState: document.visibilityState,
            focused: attention.isFocused,
            reason: type,
        });
    }

    // Public hook called by ui.js after a bot message is rendered.
    window.registerBotMessageForAttention = function registerBotMessageForAttention(msgEl, turnIndex) {
        try {
            if (!msgEl || attention.observed.has(msgEl)) return;
            attention.observed.add(msgEl);

            const chat = document.getElementById('chat-container');
            if (!chat || !window.IntersectionObserver) return;

            if (!attention.io) {
                attention.io = new IntersectionObserver((entries) => {
                    for (const entry of entries) {
                        const el = entry.target;
                        const ti = el?.dataset?.turnIndex;
                        if (!ti) continue;
                        // Require "mostly visible" to count as reading
                        const mostlyVisible = entry.isIntersecting && entry.intersectionRatio >= 0.6;
                        if (mostlyVisible) startTurn(ti);
                        else stopTurn(ti, 'not_visible');
                    }
                }, { root: chat, threshold: [0, 0.6, 1] });
            }

            // Ensure the dataset is present
            msgEl.dataset.turnIndex = String(turnIndex);
            attention.io.observe(msgEl);
        } catch (e) {
            // ignore
        }
    };

    // Page visibility & focus listeners
    document.addEventListener('visibilitychange', () => {
        attention.isPageVisible = document.visibilityState !== 'hidden';
        if (!attention.isPageVisible) flushAll('page_hidden');
        logVisibilityEvent('visibilitychange');
    });
    window.addEventListener('focus', () => {
        attention.isFocused = true;
        logVisibilityEvent('focus');
    });
    window.addEventListener('blur', () => {
        attention.isFocused = false;
        flushAll('window_blur');
        logVisibilityEvent('blur');
    });
    window.addEventListener('beforeunload', () => {
        flushAll('beforeunload');
    });
})();

// ==========================================
// SIMPLE PHASE TIMING PROXIES
// ==========================================

window.onBotResponseRendered = function onBotResponseRendered(turnIndex) {
    try {
        if (!state?.sessionId) return;
        if (state.firstLlmResponseTsMs) return;
        state.firstLlmResponseTsMs = Date.now();
        if (typeof logEvent === 'function') {
            logEvent({
                sessionId: state.sessionId,
                eventType: 'first_llm_response',
                turnIndex: String(turnIndex),
                firstLlmResponseTsMs: state.firstLlmResponseTsMs,
                phaseStartTsMs: state.phaseStartTsMs ?? null,
            });
        }
    } catch {
        // ignore
    }
};

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeApp);
} else {
    initializeApp();
}

