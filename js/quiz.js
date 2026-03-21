// ==========================================
// QUIZ FUNCTIONALITY
// ==========================================

/**
 * Show quiz view
 */
function showQuiz() {
    const minQ = Number(window.MIN_QUESTIONS_PER_TASK || 3);
    const asked = Number(state?.turnCounter || 0);
    if (asked < minQ) {
        window.alert(`Please ask at least ${minQ} questions in this task before entering the quiz. (${asked}/${minQ})`);
        return;
    }
    if (typeof window.stopQuizCountdown === 'function') {
        window.stopQuizCountdown();
    }

    // Timing proxy: moving to quiz
    try {
        const nowMs = Date.now();
        const phaseStart = (typeof state?.phaseStartTsMs === 'number') ? state.phaseStartTsMs : null;
        const firstLlm = (typeof state?.firstLlmResponseTsMs === 'number') ? state.firstLlmResponseTsMs : null;
        if (typeof logEvent === 'function' && state?.sessionId) {
            logEvent({
                sessionId: state.sessionId,
                eventType: 'move_to_quiz',
                moveToQuizTsMs: nowMs,
                phaseStartTsMs: phaseStart,
                firstLlmResponseTsMs: firstLlm,
                msFromPhaseStartToQuiz: (phaseStart ? (nowMs - phaseStart) : null),
                msFromFirstLlmToQuiz: (firstLlm ? (nowMs - firstLlm) : null),
            });
        }
    } catch (e) {
        // ignore
    }

    // Quiz timing start
    try {
        state.quizStartTsMs = Date.now();
        if (typeof logEvent === 'function' && state?.sessionId) {
            logEvent({
                sessionId: state.sessionId,
                eventType: 'quiz_start',
                quizStartTsMs: state.quizStartTsMs,
            });
        }
    } catch (e) {
        // ignore
    }

    document.getElementById('chat-view').classList.add('hidden');
    document.getElementById('quiz-view').classList.remove('hidden');

    const submitBtn = document.getElementById('quiz-submit-btn');
    if (submitBtn) submitBtn.style.display = '';

    const content = document.getElementById('quiz-content');
    content.innerHTML = '';

    const hintEl = document.querySelector('#quiz-view p.text-sm.text-indigo-600');
    if (hintEl) hintEl.textContent = getQuizHintText();

    const quizData = getQuizData();
    const pages = Array.isArray(quizData) ? quizData.slice() : [];
    const questionCount = pages.filter(item => !item.introOnly).length;
    const countEl = document.getElementById('quiz-count');
    // Quiz wizard state (single question per page)
    state.__quizWizard = {
        pages,
        pageIndex: 0,
        // questionId -> selected option index
        answers: {},
    };

    const imgClass = "max-w-full w-full max-h-[520px] object-contain rounded border border-slate-200 bg-slate-50";

    function renderPage() {
        const wiz = state.__quizWizard;
        if (!wiz || !Array.isArray(wiz.pages)) return;
        const idx = Math.min(wiz.pages.length - 1, Math.max(0, wiz.pageIndex || 0));
        wiz.pageIndex = idx;
        const item = wiz.pages[idx];

        // Update header count: show progress through answerable questions
        try {
            if (countEl) {
                if (item && item.introOnly) {
                    countEl.textContent = `Intro • ${questionCount} Questions`;
                } else {
                    // Count how many answerable questions we've *seen* up to this page
                    const seen = wiz.pages.slice(0, idx + 1).filter((x) => x && !x.introOnly).length;
                    countEl.textContent = `Question ${seen}/${questionCount}`;
                }
            }
        } catch (_) {
            // ignore
        }

        const qDiv = document.createElement('div');
        qDiv.className = "bg-white p-5 rounded-xl border border-slate-200 shadow-sm max-w-3xl mx-auto";
        const imgHtml = (item?.image) ? `<div class="mt-4"><img src="${item.image}" alt="" class="${imgClass}" onerror="this.style.display=\'none\'"></div>` : '';

        if (item?.introOnly) {
            qDiv.innerHTML = `
                <p class="text-slate-700 text-sm leading-relaxed">${item.q}</p>
                ${imgHtml}
            `;
        } else {
            const displayNum = item?.label != null ? item.label : '';
            qDiv.innerHTML = `
                <div class="text-slate-800 font-bold text-base">${displayNum ? `${displayNum}. ` : ''}${item?.q || ''}</div>
                ${imgHtml}
                <div class="space-y-2 mt-4">
                    ${(item?.opts || []).map((opt, oid) => `
                        <label class="flex items-center gap-3 p-3 rounded-xl border border-slate-100 hover:bg-indigo-50 cursor-pointer transition">
                            <input type="radio" name="q${item.id}" value="${oid}" class="accent-indigo-600 w-4 h-4">
                            <span class="text-sm text-slate-700">${opt}</span>
                        </label>
                    `).join('')}
                </div>
                <div class="mt-3 text-[11px] text-slate-500">Note: you cannot go back after clicking Next.</div>
            `;
        }

        content.innerHTML = '';
        content.appendChild(qDiv);

        // Determine button state/label
        const isLast = idx >= wiz.pages.length - 1;
        if (submitBtn) {
            submitBtn.textContent = isLast ? 'Submit' : 'Next';
        }

        const needsAnswer = !!item && !item.introOnly;
        const existing = needsAnswer ? wiz.answers[String(item.id)] : null;
        const canAdvance = !needsAnswer || (existing !== undefined && existing !== null && Number.isFinite(+existing));

        if (submitBtn) submitBtn.disabled = !canAdvance;
        if (submitBtn) submitBtn.classList.toggle('opacity-50', !canAdvance);

        // Restore selection + wire change
        if (needsAnswer) {
            const name = `q${item.id}`;
            const radios = content.querySelectorAll(`input[name="${name}"]`);
            radios.forEach((r) => {
                const v = parseInt(r.value || '', 10);
                if (existing !== null && existing !== undefined && v === parseInt(String(existing), 10)) {
                    r.checked = true;
                }
                r.addEventListener('change', () => {
                    wiz.answers[String(item.id)] = v;
                    if (submitBtn) {
                        submitBtn.disabled = false;
                        submitBtn.classList.remove('opacity-50');
                    }
                });
            });
        }

        // Button click behavior
        if (submitBtn) {
            submitBtn.onclick = () => {
                const wiz2 = state.__quizWizard;
                if (!wiz2) return;
                const i2 = wiz2.pageIndex || 0;
                const isLast2 = i2 >= wiz2.pages.length - 1;
                if (isLast2) submitQuiz();
                else {
                    wiz2.pageIndex = i2 + 1;
                    renderPage();
                }
            };
        }

        // Ensure math rendered
        if (window.MathJax?.typesetPromise) {
            window.MathJax.typesetPromise([content]).catch(() => {});
        }
    }

    renderPage();
}

/**
 * Navigate directly to quiz
 */
function goToQuizDirect() {
    if (!state?.initialized || !state?.sessionId || !state?.prolificId) {
        try {
            const pv = document.getElementById('prolific-view');
            const sv = document.getElementById('study-view');
            const cv = document.getElementById('chat-view');
            const qv = document.getElementById('quiz-view');
            if (pv) pv.classList.remove('hidden');
            if (sv) sv.classList.add('hidden');
            if (cv) cv.classList.add('hidden');
            if (qv) qv.classList.add('hidden');
        } catch (_) {}
        return;
    }
    if (typeof window.stopQuizCountdown === 'function') {
        window.stopQuizCountdown();
    }
    showQuiz();
}

/**
 * Submit quiz and calculate score
 */
function submitQuiz() {
    let score = 0;
    const userAnswers = [];

    const quizData = getQuizData();
    quizData.forEach(item => {
        if (item.introOnly) return;
        const wiz = state.__quizWizard;
        const picked = wiz?.answers ? wiz.answers[String(item.id)] : null;
        const userAnswer = (picked === 0 || picked) ? parseInt(String(picked), 10) : null;
        const isCorrect = userAnswer === item.ans;
        if (isCorrect) score++;
        
        userAnswers.push({
            questionId: item.id,
            label: item.label,
            question: item.q,
            userAnswer: userAnswer,
            correctAnswer: item.ans,
            isCorrect: isCorrect,
            options: item.opts
        });
    });
    
    // Store answers for export
    state.quizAnswers = userAnswers;
    state.quizScore = score;

    // Quiz timing end (submit)
    try {
        const nowMs = Date.now();
        const startMs = (typeof state?.quizStartTsMs === 'number') ? state.quizStartTsMs : null;
        if (typeof logEvent === 'function' && state?.sessionId) {
            logEvent({
                sessionId: state.sessionId,
                eventType: 'quiz_submit',
                quizSubmitTsMs: nowMs,
                quizStartTsMs: startMs,
                msFromQuizStartToSubmit: (startMs ? (nowMs - startMs) : null),
                score,
                totalQuestions: userAnswers.length,
            });
        }
    } catch (e) {
        // ignore
    }

    // Persist quiz answers (best-effort) so analysis doesn't rely on manual export.
    if (typeof logQuizSubmit === 'function') {
        logQuizSubmit({
            sessionId: state.sessionId,
            proofId: state?.currentProofId || null,
            phaseIndex: state?.studyPhaseIndex ?? null,
            conditionId: state?.currentConditionId || null,
            studyMode: state?.studyMode ?? null,
            interactive: state?.isInteractive ?? null,
            score,
            totalQuestions: userAnswers.length,
            answers: userAnswers,
            quizStartTsMs: (typeof state?.quizStartTsMs === 'number') ? state.quizStartTsMs : null,
            quizSubmitTsMs: Date.now(),
        });
    }

    const hasNextPhase = Array.isArray(state.studySequence) && state.studyPhaseIndex < state.studySequence.length - 1;
    const nextLabel = hasNextPhase ? 'Next Group' : 'Finish';
    
    document.getElementById('quiz-content').innerHTML = `
        <div class="flex flex-col items-center justify-center h-full text-center">
            <div class="w-20 h-20 bg-green-100 rounded-full flex items-center justify-center text-green-600 mb-4">
                <i data-lucide="trophy" class="w-10 h-10"></i>
            </div>
            <h2 class="text-3xl font-bold text-slate-800 mb-2">Quiz Complete!</h2>
            <p class="text-xl text-slate-600">You scored <span class="font-bold text-indigo-600">${score}/${userAnswers.length}</span></p>
            <div class="flex gap-3 mt-6">
                <button onclick="goToNextGroup()" class="bg-indigo-600 text-white px-6 py-2.5 rounded-xl font-bold hover:bg-indigo-700 shadow-md transition-all active:scale-95">
                    ${nextLabel}
                </button>
            </div>
        </div>
    `;

    // Hide submit button after completion
    const submitBtn = document.getElementById('quiz-submit-btn');
    if (submitBtn) submitBtn.style.display = 'none';
    safeCreateIcons();
}

function goToNextGroup() {
    const hasNextPhase = Array.isArray(state.studySequence) && state.studyPhaseIndex < state.studySequence.length - 1;
    if (!hasNextPhase) {
        location.reload();
        return;
    }

    state.studyPhaseIndex += 1;
    const next = state.studySequence[state.studyPhaseIndex];
    if (typeof window.startStudyCondition === 'function') {
        window.startStudyCondition(next);
    }
}

/**
 * Export quiz answers to JSON file
 */
function exportQuizAnswers() {
    const exportData = {
        timestamp: new Date().toISOString(),
        mode: state.isInteractive ? 'Interactive' : 'Non-Interactive',
        responsibility: document.getElementById('responsibility-slider')?.value || CONFIG.DEFAULT_RESPONSIBILITY,
        score: state.quizScore,
        totalQuestions: (typeof getQuizData === 'function' ? getQuizData().length : 0),
        answers: state.quizAnswers,
        questionsAsked: Array.from(state.usedQuestions)
    };
    
    // Create JSON file
    const jsonStr = JSON.stringify(exportData, null, 2);
    const blob = new Blob([jsonStr], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `quiz-answers-${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

