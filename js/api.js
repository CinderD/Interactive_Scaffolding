// ==========================================
// API COMMUNICATION
// ==========================================

/**
 * Fetch LLM response from API server
 * @param {string} questionText - The user's question
 * @returns {Promise<Object>} LLM response with scaffolding information
 */
async function fetchLLMResponse(questionText) {
    try {
        const proofId = state?.currentProofId || 'A';
        const referenceSlides = Array.isArray(state?.referenceSlides) ? state.referenceSlides : [];
        const referenceMode = referenceSlides.length ? 'slide' : 'general';
        const referenceSlide = referenceSlides.length ? referenceSlides[0] : (state?.referenceSlide || 1);
        // Automatic behavior:
        // - single selected slide => attach image (higher fidelity, heavier)
        // - multiple selected slides => use OCR text for up to 4 slides (cheaper, faster)
        const referenceUseImage = referenceSlides.length === 1;
        const materialSelections = Array.isArray(state?.materialSelections) && state.materialSelections.length
            ? state.materialSelections
            : ((typeof state?.materialSelection === 'string' && state.materialSelection.trim()) ? [state.materialSelection.trim()] : []);
        const isSlidesTask = (proofId === 'C' || proofId === 'D');

        const response = await fetch(`${CONFIG.API_BASE_URL}/api/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                question: questionText,
                proofId,
                conditionId: state?.currentConditionId || null,
                phaseIndex: state?.studyPhaseIndex ?? null,
                referenceMode,
                referenceSlide,
                referenceSlides,
                referenceUseImage,
                taskContext: {
                    taskType: isSlidesTask ? 'slides' : 'data',
                    proofId,
                    phaseIndex: state?.studyPhaseIndex ?? null,
                    conditionId: state?.currentConditionId ?? null,
                    referenceMode,
                    referenceSlide,
                    referenceSlides,
                    referenceUseImage,
                    materialSelections,
                }
            })
        });
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.error || `API error: ${response.status}`);
        }
        
        const data = await response.json();
        
        // Validate response structure
        if (!data.hasOwnProperty('responseText') && !data.hasOwnProperty('text')) {
            throw new Error('Invalid response format from API');
        }
        
        return data;
    } catch (error) {
        console.error('Error fetching LLM response:', error);
        // Fallback to a helpful error response
        return {
            usesScaffolding: false,
            scaffoldType: null,
            scaffoldIntent: null,
            responseText: `<p class="text-red-600 font-semibold">⚠️ API Connection Error</p><p>Error: ${error.message}</p><p class="text-xs text-slate-500 mt-2">Please ensure the API server is running at ${CONFIG.API_BASE_URL}. Check the console for details.</p>`,
            maskedWords: []
        };
    }
}

async function postLog(path, payload) {
    try {
        await fetch(`${CONFIG.API_BASE_URL}${path}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload),
        });
    } catch (e) {
        // Best-effort only; never block UI.
        console.warn('Log post failed:', path, e);
    }
}

function logTurn({ sessionId, turnIndex, userText, llmResponse }) {
    if (!sessionId) return;
    return postLog('/api/log/turn', {
        sessionId,
        turnIndex,
        userText,
        llmResponse,
        proofId: state?.currentProofId || null,
        conditionId: state?.currentConditionId || null,
        phaseIndex: state?.studyPhaseIndex ?? null,
        studyMode: state?.studyMode ?? null,
        interactive: state?.isInteractive ?? null,
        clientTs: new Date().toISOString(),
    });
}

function logScratch({ sessionId, turnIndex, maskId, maskedText, points, meta }) {
    if (!sessionId || !maskId) return;
    return postLog('/api/log/scratch', {
        sessionId,
        prolificId: state?.prolificId || null,
        turnIndex,
        maskId,
        maskedText,
        points,
        meta,
        proofId: state?.currentProofId || null,
        conditionId: state?.currentConditionId || null,
        phaseIndex: state?.studyPhaseIndex ?? null,
        studyMode: state?.studyMode ?? null,
        interactive: state?.isInteractive ?? null,
        clientTs: new Date().toISOString(),
    });
}

function logStudyStart({ sessionId, studyMode, studySequence }) {
    if (!sessionId) return;
    return postLog('/api/log/study_start', {
        sessionId,
        prolificId: state?.prolificId || null,
        studyMode: studyMode ?? null,
        studySequence: Array.isArray(studySequence) ? studySequence : null,
        clientTs: new Date().toISOString(),
    });
}

function logEvent(payload) {
    if (!payload || !payload.sessionId) return;
    return postLog('/api/log/event', {
        ...payload,
        prolificId: payload.prolificId ?? (state?.prolificId || null),
        proofId: payload.proofId ?? (state?.currentProofId || null),
        conditionId: payload.conditionId ?? (state?.currentConditionId || null),
        phaseIndex: payload.phaseIndex ?? (state?.studyPhaseIndex ?? null),
        studyMode: payload.studyMode ?? (state?.studyMode ?? null),
        interactive: payload.interactive ?? (state?.isInteractive ?? null),
        clientTs: payload.clientTs ?? new Date().toISOString(),
    });
}

function logQuizSubmit({ sessionId, proofId, phaseIndex, conditionId, studyMode, interactive, score, totalQuestions, answers }) {
    if (!sessionId) return;
    return postLog('/api/log/quiz', {
        sessionId,
        prolificId: state?.prolificId || null,
        proofId: proofId ?? null,
        phaseIndex: phaseIndex ?? null,
        conditionId: conditionId ?? null,
        studyMode: studyMode ?? null,
        interactive: interactive ?? null,
        score: score ?? null,
        totalQuestions: totalQuestions ?? null,
        answers: Array.isArray(answers) ? answers : null,
        clientTs: new Date().toISOString(),
    });
}

    // ==========================================
    // Hidden export: Self-explanation questions
    // ==========================================

    async function logSelfExplanationQuestions(payload) {
        try {
            await fetch(`${CONFIG.API_BASE_URL}/api/log/self_explanation_questions`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload || {}),
            });
        } catch (e) {
            // Best-effort only
            console.warn('logSelfExplanationQuestions failed:', e);
        }
    }

