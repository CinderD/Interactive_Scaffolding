"""
Flask API server for OpenAI integration
Handles chat requests and returns structured scaffolding responses
"""
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from openai import OpenAI
import io
import json
import os
from datetime import datetime, timezone
import re
import base64
import traceback

import pandas as pd

from dotenv import load_dotenv

try:
    import fcntl  # POSIX file locking (macOS/Linux)
except Exception:  # pragma: no cover
    fcntl = None

load_dotenv()

APP_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(APP_DIR, 'logs')
os.makedirs(LOG_DIR, exist_ok=True)

REVIEW_DIR = os.path.join(LOG_DIR, 'reviews')
os.makedirs(REVIEW_DIR, exist_ok=True)


def _safe_session_id(session_id: str) -> str:
    session_id = str(session_id or '').strip()
    # Prevent path traversal / weird filesystem chars.
    safe = re.sub(r'[^a-zA-Z0-9._-]+', '_', session_id)
    safe = safe.strip('._-') or 'unknown'
    return safe[:128]


def _append_jsonl(path: str, payload: dict) -> None:
    payload = dict(payload)
    payload['_server_ts'] = datetime.now(timezone.utc).isoformat()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    line = json.dumps(payload, ensure_ascii=False) + "\n"
    with open(path, 'a', encoding='utf-8') as f:
        # Prevent interleaved writes when multiple requests log concurrently.
        if fcntl is not None:
            try:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            except Exception:
                pass
        try:
            f.write(line)
            f.flush()
            try:
                os.fsync(f.fileno())
            except Exception:
                pass
        finally:
            if fcntl is not None:
                try:
                    fcntl.flock(f.fileno(), fcntl.LOCK_UN)
                except Exception:
                    pass


def _read_jsonl(path: str, limit: int | None = None) -> list[dict]:
    out: list[dict] = []
    if not os.path.exists(path):
        return out
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                continue
            if isinstance(limit, int) and limit > 0 and len(out) >= limit:
                break
    return out


def _read_json(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, 'r', encoding='utf-8') as f:
            obj = json.load(f)
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


def _write_json_atomic(path: str, obj: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)

app = Flask(__name__)

# Enable CORS for browser clients.
# We keep it permissive for this demo so teammates can access via port-forwarding.
# This also ensures CORS headers are present on error responses.
CORS(
    app,
    resources={r"/api/*": {"origins": "*"}, r"/health": {"origins": "*"}},
    supports_credentials=False,
    allow_headers=["Content-Type", "Authorization"],
    methods=["GET", "POST", "OPTIONS"],
    max_age=86400,
)


@app.after_request
def _add_cors_headers(resp):
    # Belt-and-suspenders: make sure CORS headers exist even if an exception handler returns early.
    resp.headers.setdefault("Access-Control-Allow-Origin", "*")
    resp.headers.setdefault("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
    resp.headers.setdefault("Access-Control-Allow-Headers", "Content-Type,Authorization")
    return resp

# OpenAI Configuration
# Load from environment variables for security
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")  # back-compat default
OPENAI_MODEL_TEXT = os.getenv("OPENAI_MODEL_TEXT", OPENAI_MODEL)
OPENAI_MODEL_VISION = os.getenv("OPENAI_MODEL_VISION", "gpt-4o")
OPENAI_OCR_MODEL = os.getenv("OPENAI_OCR_MODEL", "gpt-4o-mini")
OPENAI_SLIDES_INDEX_MODEL = os.getenv("OPENAI_SLIDES_INDEX_MODEL", "gpt-4o-mini")
OPENAI_MAX_COMPLETION_TOKENS = int(os.getenv("OPENAI_MAX_COMPLETION_TOKENS", "1200") or 1200)
try:
    _TEMP_RAW = os.getenv("OPENAI_TEMPERATURE", "")
    OPENAI_TEMPERATURE = float(_TEMP_RAW) if _TEMP_RAW.strip() else None
except Exception:
    OPENAI_TEMPERATURE = None

# Initialize OpenAI client
def get_openai_client():
    """Initialize OpenAI client with API key"""
    try:
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY environment variable is required")

        return OpenAI(api_key=OPENAI_API_KEY)
    except Exception as e:
        print(f"Error initializing OpenAI client: {e}")
        raise


def _maybe_set_temperature(create_kwargs: dict, *, model: str, temperature: float | None) -> None:
    """Match the calling convention used in semantic_filter_coding_english_gpt4o_raw.py."""
    if temperature is None:
        return
    # Some models/deployments (e.g., gpt-5.1-chat) may not support temperature=0.0; use default instead.
    if temperature == 0.0 and "gpt-5" in (model or "").lower():
        return
    create_kwargs["temperature"] = temperature


def _chat_json(
    *,
    client: OpenAI,
    model: str,
    messages: list[dict],
    max_completion_tokens: int,
    timeout: int,
    temperature: float | None,
) -> dict:
    """
    Robust JSON chat call:
    - Prefer response_format=json_object
    - If unsupported, retry without response_format and attempt JSON parse.
    """
    create_kwargs: dict = {
        "model": model,
        "messages": messages,
        "max_completion_tokens": max_completion_tokens,
        "timeout": timeout,
        "response_format": {"type": "json_object"},
    }
    _maybe_set_temperature(create_kwargs, model=model, temperature=temperature)
    try:
        resp = client.chat.completions.create(**create_kwargs)
        content = (resp.choices[0].message.content or "").strip()
        return json.loads(content) if content else {}
    except Exception as e:
        lower = str(e).lower()
        if "response_format" in lower or "unsupported" in lower:
            # Some deployments may not support json_object response_format.
            create_kwargs.pop("response_format", None)
            resp = client.chat.completions.create(**create_kwargs)
            content = (resp.choices[0].message.content or "").strip()
            m = re.search(r"\{.*\}", content, re.DOTALL)
            if m:
                content = m.group(0)
            return json.loads(content) if content else {}
        raise


def _chat_text(
    *,
    client: OpenAI,
    model: str,
    messages: list[dict],
    timeout: int,
    temperature: float | None,
) -> str:
    """Plain-text chat call (no JSON response_format)."""
    create_kwargs: dict = {
        "model": model,
        "messages": messages,
        "timeout": timeout,
    }
    _maybe_set_temperature(create_kwargs, model=model, temperature=temperature)
    resp = client.chat.completions.create(**create_kwargs)
    return (resp.choices[0].message.content or "").strip()

_SCAFFOLDING_BASE_PROMPT = """You are an intelligent tutoring system. Your role is to help students learn from slides, data-analysis tasks, and quiz preparation through adaptive scaffolding.

## Scaffolding Framework

### What counts as “Scaffolding” (`usesScaffolding=true`)
Scaffolding is **temporary, adaptive support** that helps the learner do/understand something they could not yet manage alone.
It should have **pedagogical value-add**: it teaches a reusable way to think, helps the learner choose what to do next, or supports persistence—not just delivering an answer.

Practical signals scaffolding is present:
- **Contingent**: tailored to the student’s question/state (“stuck”, confusion, next-step need).
- **Transfer of responsibility**: prompts the student to attempt, predict, justify, or choose.
- **Fading**: gives only as much help as needed (nudge → steps → worked move).

Non-signals (do NOT set `usesScaffolding=true` just for these):
- Standard politeness/closings (“Happy to help”, “Let me know if you have questions”).
- Pure info-gathering with no learning strategy (“paste logs/stack trace” without why/plan).
- Purely procedural “click here then there” steps with no conceptual/strategic rationale.
- Direct answer-only content with no learning bottleneck addressed.

### Scaffolding Means (Methods) — choose exactly ONE `scaffoldType`:
1. **Hinting**: Give partial cues or guiding questions that move the student forward **without** fully doing the step for them.
2. **Explaining**: Provide **why/how** (mechanism, rationale, underlying logic) that deepens understanding beyond a surface description.
3. **Instructing**: Provide a **problem-solving process** (what to do next / what to check / reusable procedure).
4. **Modeling**: Show a short **worked example/reasoning move** that the student can emulate.

### `scaffoldType` decision rules (strict tie-breaks)
- Prefer **hinting** when the student can likely continue with a nudge, cue, or check question.
- Prefer **explaining** when the blocker is conceptual (term meaning, why this relation holds, interpretation of statistic/graph).
- Prefer **instructing** when the student needs sequencing/process (how to run analysis, how to verify result, what step comes next).
- Prefer **modeling** when a compact worked mini-example is the clearest way forward.
- If two seem possible, use this priority: **hinting > instructing > explaining > modeling** unless the user explicitly asks for an example.

### Scaffolding Intentions (Purposes) — choose one `scaffoldIntent` (PRIMARY goal):
- **Cognitive**: Help the learner understand or reason (explain/structure the proof logic; reduce complexity; highlight key relations).
- **Metacognitive**: Help the learner **orient and decide** (clarify goals/constraints; choose what to focus on next; plan the approach).
- **Affect**: Support persistence/engagement **in a functional way** (normalize difficulty, reduce frustration, encourage continued effort) while still moving the task forward.

Intent tie-breaks:
- If unsure between Metacognitive vs Cognitive, prefer **Cognitive**.
- Choose **Affect** only when the encouragement is explicit and functional (not just generic friendliness).

## Current Context
{PROOF_CONTEXT}

## Your Task
When a student asks a question:
1. Decide whether scaffolding is needed.
2. If needed, choose exactly one `scaffoldType` and one primary `scaffoldIntent`.
3. Generate a clear, concise, task-grounded response.
4. Mark only high-value scaffolding sentences with `<MASK>...</MASK>`.
5. Return strict JSON only.

## Masking Rules (sentence-level scratch-off)
Masking is for *productive struggle*: the student should try first, then scratch to reveal scaffolding.

Pick **1–2** masked sentences total (never zero when `usesScaffolding=true`).
Default to **1** masked sentence unless a second mask is clearly necessary.

What to mask:
- Sentences that contain a **scaffolding move** (i.e., a concrete instance of the chosen scaffolding means) with **pedagogical value-add**, such as:
    - **Hinting**: a nudge, cue, or guiding question that points to the next inference without completing it.
    - **Instructing**: an actionable problem-solving procedure/plan (what to check/try next and in what order).
    - **Explaining**: a compact **why/how** mechanism that unlocks understanding (not just restating facts).
    - **Modeling**: a short worked reasoning move the student can emulate.

Prefer masking the *highest-leverage* help sentences (the ones that would most reduce struggle if revealed), not background information.

What NOT to mask:
- Purely contextual setup, restating the question, or navigation text (e.g., “Here’s the idea…”, “Let’s look at the proof…”) that does not teach/guide.
- Standard politeness/closings (“Hope this helps”, “Let me know if you have questions”).
- Purely affective encouragement that is not paired with an actionable move (keep motivation visible).
- Purely descriptive statements that only paraphrase what the solution says (no why/how, no strategy).
- Anything required for basic comprehension of the task (do NOT hide the entire goal/ask).
- The entire response: leave at least one clear unmasked sentence that orients the student on what to attempt before scratching.

Constraints:
- Each mask must wrap a FULL sentence (include its punctuation).
- Do not mask partial spans inside a sentence.
- `maskedWords` MUST exactly equal the list of strings inside `<MASK>...</MASK>`, in order of appearance.
- Keep most of the response visible: masked sentences should be a minority of the full response.
- Never mask more than half of all sentences in `responseText`.
- If `usesScaffolding=false`, set `scaffoldType=null`, `scaffoldIntent=null`, and `maskedWords=[]`.

## Response Format
You MUST respond with valid JSON in this exact structure:
{
    "usesScaffolding": true or false,
    "scaffoldType": "hinting" or "explaining" or "instructing" or "modeling" or null,
    "scaffoldIntent": "cognitive" or "metacognitive" or "affect" or null,
    "responseText": "Your response text here. Wrap FULL scaffolding sentences with <MASK>sentence</MASK> so the student can scratch to reveal them.",
    "maskedWords": ["sentence 1", "sentence 2"]
}

**Important Guidelines:**
- Only use scaffolding when it genuinely helps learning
- Choose the means that best fits the question type
- Mask only 1-3 scaffolding sentences per response (not too many)
- Mask whole sentences (not individual keywords)
- Ensure the response is pedagogically sound and helpful
- Always return valid JSON - use null (not "null" string) when scaffolding is not used
"""

_TASK_CONTEXT_A = """The learner is completing a data-analysis learning task using a preloaded animals dataset `df`.

They can run Python code in the on-page code cells to explore the data. The dataset includes columns such as:
Name, Species, Sex, Age_years, Fixed, Legs, Weight_lbs, Time_to_Adoption_weeks.

Your job is to answer questions about the task and guide the learner, ideally by suggesting small, testable code steps and interpreting outputs.
"""

_TASK_CONTEXT_E = """The learner is completing a data-analysis learning task using a preloaded global food supply dataset `df`.

They can run Python code in the on-page code cells to explore the data. The dataset includes columns such as:
Country, agricultural land as percent of land area (2017), pop density per sq km (2017),
GDP per capita (PPP), percent overweight (2016), CO2 emissions per capita (2020),
daily caloric supply, animal/vegetal protein supply, Religious Majority, Region, Landlocked?, Population (2017), and more.

Your job is to answer questions about histograms and the task, guide the learner in making histograms / binned counts, and interpreting shape (skewness, peaks, gaps, and variability).
"""

_TASK_CONTEXT_C = """The learner is studying linear regression using a deck of 12 slides (images).

When the user asks a question, you may be given:
- a 'general' mode (no specific slide selected), or
- a 'slide' mode with the text extracted from the selected slide.

Your job is to answer questions about linear regression and the slides, using the provided slide text as primary evidence when available.
"""

_TASK_CONTEXT_D = """The learner is studying histograms (interpreting shape) using a small deck of slides (images).

When the user asks a question, you may be given:
- a 'general' mode (no specific slide selected), or
- a 'slide' mode with the text extracted from the selected slide.

Your job is to answer questions about histograms and the slides, using the provided slide text as primary evidence when available.
"""

_SLIDES_CONFIG: dict[str, dict] = {
    "C": {
        "dir": os.path.join(APP_DIR, "img", "learning-c"),
        "count": 12,
        "ocr_cache": os.path.join(LOG_DIR, "slides", "learning_c_ocr.json"),
        "index_cache": os.path.join(LOG_DIR, "slides", "learning_c_index.json"),
    },
    "D": {
        "dir": os.path.join(APP_DIR, "img", "learning-d"),
        "count": 9,
        "ocr_cache": os.path.join(LOG_DIR, "slides", "learning_d_ocr.json"),
        "index_cache": os.path.join(LOG_DIR, "slides", "learning_d_index.json"),
    },
}


def _get_slides_cfg(proof_id: str) -> dict:
    pid = str(proof_id or "").strip().upper()
    if pid not in _SLIDES_CONFIG:
        raise ValueError(f"Slides not configured for proof_id={pid}")
    return _SLIDES_CONFIG[pid]


def _load_slides_cache(cache_path: str) -> dict:
    try:
        if os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8") as f:
                obj = json.load(f)
            return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}
    return {}


def _save_slides_cache(cache_path: str, cache: dict) -> None:
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    tmp = cache_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    os.replace(tmp, cache_path)


def _load_slides_index_cache(cache_path: str) -> dict:
    try:
        if os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8") as f:
                obj = json.load(f)
            return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}
    return {}


def _save_slides_index_cache(cache_path: str, cache: dict) -> None:
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    tmp = cache_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    os.replace(tmp, cache_path)


def _slide_image_path(*, proof_id: str, slide_index_1based: int) -> str:
    cfg = _get_slides_cfg(proof_id)
    n = int(slide_index_1based)
    count = int(cfg.get("count") or 0)
    if n < 1 or n > count:
        raise ValueError(f"slide index out of range (1-{count})")
    return os.path.join(str(cfg["dir"]), f"slide{n}.png")


def get_slide_data_url(*, proof_id: str, slide_index_1based: int) -> str:
    slide_path = _slide_image_path(proof_id=proof_id, slide_index_1based=slide_index_1based)
    if not os.path.exists(slide_path):
        raise FileNotFoundError(f"Slide image not found: {slide_path}")
    with open(slide_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _ocr_slide_with_openai(*, client: OpenAI, slide_path: str) -> str:
    with open(slide_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    data_url = f"data:image/png;base64,{b64}"

    messages = [
        {
            "role": "system",
            "content": (
                "You are an OCR and slide transcription tool. "
                "Extract ALL readable text from the slide image. "
                "Return plain text only. Preserve headings and bullet lines when possible."
            ),
        },
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Transcribe this slide."},
                {"type": "image_url", "image_url": {"url": data_url}},
            ],
        },
    ]

    return _chat_text(
        client=client,
        model=OPENAI_OCR_MODEL,
        messages=messages,
        timeout=60,
        temperature=0.0,
    )


def get_slide_text(*, proof_id: str, slide_index_1based: int) -> str:
    cfg = _get_slides_cfg(proof_id)
    cache_path = str(cfg["ocr_cache"])
    cache = _load_slides_cache(cache_path)
    key = str(int(slide_index_1based))
    if key in cache and isinstance(cache.get(key), str) and cache[key].strip():
        return cache[key].strip()

    slide_path = _slide_image_path(proof_id=proof_id, slide_index_1based=slide_index_1based)
    if not os.path.exists(slide_path):
        raise FileNotFoundError(f"Slide image not found: {slide_path}")

    client = get_openai_client()
    text = _ocr_slide_with_openai(client=client, slide_path=slide_path)
    cache[key] = text or "(no text detected)"
    _save_slides_cache(cache_path, cache)
    return cache[key]


def _summarize_slide_text(*, client: OpenAI, slide_text: str) -> str:
    """Return a short, course-aligned 1–2 sentence summary with key terms."""
    slide_text = (slide_text or "").strip()
    if not slide_text or slide_text == "(no text detected)":
        return "(No readable text detected on this slide.)"

    messages = [
        {
            "role": "system",
            "content": (
                "You are summarizing ONE lecture slide for a learning tutor. "
                "Write 1–2 concise sentences capturing the main takeaway, "
                "and include 1–3 key terms in parentheses at the end. "
                "Do not add extra commentary."
            ),
        },
        {"role": "user", "content": slide_text},
    ]

    return _chat_text(
        client=client,
        model=OPENAI_SLIDES_INDEX_MODEL,
        messages=messages,
        timeout=60,
        temperature=0.2,
    )


def get_slide_summary(*, proof_id: str, slide_index_1based: int) -> str:
    cfg = _get_slides_cfg(proof_id)
    cache_path = str(cfg["index_cache"])
    cache = _load_slides_index_cache(cache_path)
    key = str(int(slide_index_1based))
    if key in cache and isinstance(cache.get(key), str) and cache[key].strip():
        return cache[key].strip()

    slide_text = get_slide_text(proof_id=proof_id, slide_index_1based=slide_index_1based)
    client = get_openai_client()
    summary = _summarize_slide_text(client=client, slide_text=slide_text)
    cache[key] = summary or "(summary unavailable)"
    _save_slides_index_cache(cache_path, cache)
    return cache[key]


def get_slides_index_summary(*, proof_id: str) -> str:
    """Return a compact index (Slide 1–N) for general questions."""
    cfg = _get_slides_cfg(proof_id)
    count = int(cfg.get("count") or 0)
    lines: list[str] = []
    for i in range(1, count + 1):
        try:
            s = get_slide_summary(proof_id=proof_id, slide_index_1based=i)
        except Exception as e:
            s = f"(index unavailable: {e})"
        # Keep each line short-ish
        s = re.sub(r"\s+", " ", str(s)).strip()
        lines.append(f"{i}. {s}")
    return "\n".join(lines)


def get_scaffolding_system_prompt(*, proof_id: str, task_context: str | None = None) -> str:
    pid = str(proof_id or 'A').strip().upper()
    if pid == "C":
        base_ctx = _TASK_CONTEXT_C
    elif pid == "D":
        base_ctx = _TASK_CONTEXT_D
    elif pid == "E":
        base_ctx = _TASK_CONTEXT_E
    else:
        base_ctx = _TASK_CONTEXT_A
    if task_context and str(task_context).strip():
        base_ctx = base_ctx + "\n\n=== Runtime Task Context (authoritative) ===\n" + str(task_context).strip()
    return _SCAFFOLDING_BASE_PROMPT.replace('{PROOF_CONTEXT}', base_ctx)

def create_chat_prompt(user_question):
    """Create the full prompt for the LLM"""
    return f"""Based on the scaffolding framework and the task context, respond to this student question:

**Student Question:** {user_question}

IMPORTANT: You must respond with ONLY valid JSON in the exact format specified. Do not include any text before or after the JSON. The JSON must be parseable.

Examples (different scaffoldType; do NOT copy verbatim):
{{
    "usesScaffolding": true,
    "scaffoldType": "hinting",
    "scaffoldIntent": "cognitive",
    "responseText": "<MASK>Before computing, check what trend direction you would expect from the scatter plot.</MASK> Then verify whether your computed slope sign matches that expectation.",
    "maskedWords": ["Before computing, check what trend direction you would expect from the scatter plot."]
}}

{{
    "usesScaffolding": true,
    "scaffoldType": "explaining",
    "scaffoldIntent": "cognitive",
    "responseText": "In a histogram, skewness describes which side has the longer tail. <MASK>If the right tail is longer, that is right-skew, and high-value outliers can pull the mean above the median.</MASK>",
    "maskedWords": ["If the right tail is longer, that is right-skew, and high-value outliers can pull the mean above the median."]
}}

{{
    "usesScaffolding": true,
    "scaffoldType": "instructing",
    "scaffoldIntent": "metacognitive",
    "responseText": "<MASK>Use this process: (1) choose the exact column, (2) build bins and binned counts, (3) compute min/max/IQR/range, (4) use those values to answer variability.</MASK>",
    "maskedWords": ["Use this process: (1) choose the exact column, (2) build bins and binned counts, (3) compute min/max/IQR/range, (4) use those values to answer variability."]
}}

{{
    "usesScaffolding": true,
    "scaffoldType": "modeling",
    "scaffoldIntent": "cognitive",
    "responseText": "<MASK>Mini-example: if bins are [0,10,20] and values are [3,7,14], then counts are [0,10):2 and [10,20):1; this is the format you should produce before interpreting shape and variability.</MASK>",
    "maskedWords": ["Mini-example: if bins are [0,10,20] and values are [3,7,14], then counts are [0,10):2 and [10,20):1; this is the format you should produce before interpreting shape and variability."]
}}"""

@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat requests and return structured scaffolding responses"""
    try:
        data = request.json
        user_question = data.get('question', '')
        proof_id = data.get('proofId', 'A')
        reference_mode = str(data.get('referenceMode', 'general') or 'general').strip().lower()
        reference_slide = data.get('referenceSlide', None)
        reference_slides = data.get('referenceSlides', None)
        reference_use_image = bool(data.get('referenceUseImage', False))
        task_context_obj = data.get('taskContext', None)
        
        if not user_question:
            return jsonify({'error': 'Question is required'}), 400
        
        # Get OpenAI client
        client = get_openai_client()

        # Build runtime context (slides: optionally include selected slide text)
        runtime_ctx_parts: list[str] = []
        if isinstance(task_context_obj, dict):
            try:
                runtime_ctx_parts.append("taskContext=" + json.dumps(task_context_obj, ensure_ascii=False))
            except Exception:
                runtime_ctx_parts.append(f"taskContext={str(task_context_obj)}")

            # Explicit excerpt(s) from the learning material (authoritative evidence)
            try:
                excerpts: list[str] = []
                ms_list = task_context_obj.get("materialSelections", None)
                if isinstance(ms_list, list):
                    excerpts = [str(x) for x in ms_list if isinstance(x, (str, int, float)) and str(x).strip()]
                else:
                    ms = task_context_obj.get("materialSelection", None)
                    if isinstance(ms, str) and ms.strip():
                        excerpts = [ms]

                excerpts = [re.sub(r"\s+", " ", s).strip()[:1200] for s in excerpts if str(s).strip()]
                if excerpts:
                    runtime_ctx_parts.append("selectedMaterialExcerpts:\n" + "\n---\n".join(excerpts[:4]))
            except Exception:
                pass

        pid = str(proof_id or "").strip().upper()
        if pid in ('C', 'D'):
            try:
                slide_count = int(_get_slides_cfg(pid).get("count") or 0)
            except Exception:
                slide_count = 0
            runtime_ctx_parts.append(f"referenceMode={reference_mode}")
            if reference_mode == 'general':
                # Provide a compact slide index so general questions stay aligned with the deck.
                try:
                    runtime_ctx_parts.append("slidesIndex:\n" + get_slides_index_summary(proof_id=pid))
                except Exception as e:
                    runtime_ctx_parts.append(f"slidesIndexError={str(e)}")
            if reference_mode == 'slide' and reference_slide is not None:
                try:
                    slide_idx = int(reference_slide)
                    slide_text = get_slide_text(proof_id=pid, slide_index_1based=slide_idx)
                    runtime_ctx_parts.append(f"selectedSlide={slide_idx}")
                    runtime_ctx_parts.append("selectedSlideText:\n" + slide_text)
                except Exception as e:
                    runtime_ctx_parts.append(f"selectedSlideError={str(e)}")

            # Multi-slide references (preferred when user selects multiple)
            slide_list: list[int] = []
            try:
                if isinstance(reference_slides, list) and reference_slides:
                    slide_list = [int(x) for x in reference_slides]
                elif isinstance(task_context_obj, dict) and isinstance(task_context_obj.get("referenceSlides"), list):
                    slide_list = [int(x) for x in (task_context_obj.get("referenceSlides") or [])]
            except Exception:
                slide_list = []
            slide_list = sorted({x for x in slide_list if 1 <= x <= slide_count})
            if slide_list:
                runtime_ctx_parts.append("selectedSlides=" + ",".join(str(x) for x in slide_list))
                # Include text for each selected slide (OCR cached)
                texts: list[str] = []
                for x in slide_list[:4]:  # cap to avoid huge prompts
                    try:
                        texts.append(f"[Slide {x}]\n" + get_slide_text(proof_id=pid, slide_index_1based=x))
                    except Exception as e:
                        texts.append(f"[Slide {x}] (error: {e})")
                runtime_ctx_parts.append("selectedSlidesText:\n" + "\n\n".join(texts))

        runtime_ctx = "\n".join([p for p in runtime_ctx_parts if p])
        
        # Create messages for chat completion
        system_msg = {"role": "system", "content": get_scaffolding_system_prompt(proof_id=proof_id, task_context=runtime_ctx)}
        user_prompt = create_chat_prompt(user_question)

        # Optional heavy mode: include the selected slide image directly for better fidelity.
        # Only used when explicitly toggled.
        if pid in ('C', 'D') and reference_mode == 'slide' and reference_use_image and reference_slide is not None:
            try:
                slide_idx = int(reference_slide)
                data_url = get_slide_data_url(proof_id=pid, slide_index_1based=slide_idx)
                messages = [
                    system_msg,
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": user_prompt},
                            {"type": "image_url", "image_url": {"url": data_url}},
                        ],
                    },
                ]
            except Exception as e:
                # Fall back to text-only if image attach fails
                runtime_ctx_fallback = (runtime_ctx + f"\nselectedSlideImageError={str(e)}").strip()
                system_msg = {"role": "system", "content": get_scaffolding_system_prompt(proof_id=proof_id, task_context=runtime_ctx_fallback)}
                messages = [system_msg, {"role": "user", "content": user_prompt}]
        else:
            messages = [system_msg, {"role": "user", "content": user_prompt}]
        
        # Choose model: if request includes an image, use a vision-capable model.
        has_image = any(
            isinstance(m, dict)
            and isinstance(m.get("content"), list)
            and any(isinstance(p, dict) and p.get("type") == "image_url" for p in (m.get("content") or []))
            for m in messages
        )
        model = OPENAI_MODEL_VISION if has_image else OPENAI_MODEL_TEXT

        # Call OpenAI API (robust JSON mode with fallback)
        try:
            result = _chat_json(
                client=client,
                model=model,
                messages=messages,
                max_completion_tokens=OPENAI_MAX_COMPLETION_TOKENS,
                timeout=60,
                temperature=OPENAI_TEMPERATURE,
            )
        except Exception as e:
            return jsonify({'error': f'LLM call failed: {str(e)}'}), 500
        
        # Validate required fields
        if 'responseText' not in result and 'text' not in result:
            return jsonify({
                'error': 'Missing responseText in LLM response',
                'received': list(result.keys())
            }), 500
        
        # Validate and process the response
        if 'responseText' in result:
            # Normalize scaffoldType values (make it harder to get stuck on one label)
            raw_scaffold_type = result.get('scaffoldType')
            if isinstance(raw_scaffold_type, str):
                st = raw_scaffold_type.strip().lower()
                scaffold_type_map = {
                    'hint': 'hinting',
                    'hints': 'hinting',
                    'hinting': 'hinting',
                    'explain': 'explaining',
                    'explains': 'explaining',
                    'explaining': 'explaining',
                    'instruct': 'instructing',
                    'instruction': 'instructing',
                    'instructions': 'instructing',
                    'instructing': 'instructing',
                    'model': 'modeling',
                    'models': 'modeling',
                    'modeling': 'modeling',
                }
                result['scaffoldType'] = scaffold_type_map.get(st, raw_scaffold_type)

            # Convert <MASK> tags to HTML span elements for frontend
            text = result['responseText']

            # If the model provided `maskedWords` but did not include <MASK> tags,
            # try to insert <MASK> tags into the plain text before converting to HTML.
            original_masked_words = result.get('maskedWords')
            if '<MASK>' not in text and isinstance(original_masked_words, list) and original_masked_words:
                candidates = [str(x).strip() for x in original_masked_words if str(x).strip()]
                # Prefer longer phrases first to reduce partial overlaps.
                candidates = sorted(dict.fromkeys(candidates), key=len, reverse=True)[:5]
                for phrase in candidates:
                    # Replace first occurrence only.
                    pattern = re.escape(phrase)
                    if re.search(pattern, text):
                        text = re.sub(pattern, f"<MASK>{phrase}</MASK>", text, count=1)

            # Enforce sentence-level masking cap by unmasking extras (keeps UX consistent and prevents over-masking)
            mask_count = 0
            def _limit_masks(match):
                nonlocal mask_count
                mask_count += 1
                content = match.group(1)
                if mask_count <= 3:
                    return f"<MASK>{content}</MASK>"
                return content
            text = re.sub(r'<MASK>(.*?)</MASK>', _limit_masks, text, flags=re.DOTALL)

            # Derive maskedWords from the actual <MASK> tags to keep server/frontend consistent
            extracted = re.findall(r'<MASK>(.*?)</MASK>', text, flags=re.DOTALL)
            extracted = [re.sub(r'\s+', ' ', s).strip() for s in extracted]
            extracted = [s for s in extracted if s]
            result['maskedWords'] = extracted
            
            # IMPORTANT: Keep <MASK>...</MASK> tags in responseText.
            # The frontend renders Markdown and then converts <MASK> blocks into scratch-off spans.
            result['responseText'] = text
        
        return jsonify(result)
        
    except json.JSONDecodeError as e:
        return jsonify({'error': f'Invalid JSON response from LLM: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/code/execute', methods=['POST'])
def execute_code():
    """Execute student Python code against a preloaded dataset (depends on proofId)."""
    try:
        payload = request.json or {}
        code = payload.get("code", "")
        proof_id = str(payload.get("proofId", "A") or "A").strip().upper()
        if not isinstance(code, str) or not code.strip():
            return jsonify({"error": "Code is required.", "stdout": "", "resultRepr": None}), 400

        if proof_id == "E":
            csv_path = os.path.join(APP_DIR, "data", "food.csv")
            dataset_name = "food dataset"
        else:
            csv_path = os.path.join(APP_DIR, "data", "animals.csv")
            dataset_name = "animals dataset"
        try:
            df = pd.read_csv(csv_path)
        except Exception as e:
            return jsonify({"error": f"Failed to load {dataset_name}: {e}", "stdout": "", "resultRepr": None}), 500

        stdout_buf = io.StringIO()
        exec_globals: dict = {"__name__": "__student__", "df": df, "pd": pd}
        exec_locals: dict = {}

        try:
            old_stdout = os.sys.stdout
            os.sys.stdout = stdout_buf
            try:
                exec(code, exec_globals, exec_locals)
            finally:
                os.sys.stdout = old_stdout
        except Exception:
            tb = traceback.format_exc()
            return jsonify(
                {
                    "error": tb,
                    "stdout": stdout_buf.getvalue(),
                    "resultRepr": None,
                }
            ), 200

        # If the student's code printed output, prefer stdout only to avoid duplicate
        # representations (e.g., printing `result` and also returning its repr()).
        stdout_text = stdout_buf.getvalue()
        result_repr = None
        if not (stdout_text and stdout_text.strip()):
            result_value = exec_locals.get("result", None)
            try:
                result_repr = repr(result_value)
            except Exception:
                result_repr = "<unrepresentable result>"

        return jsonify(
            {
                "error": None,
                "stdout": stdout_text,
                "resultRepr": result_repr,
            }
        )
    except Exception as e:
        tb = traceback.format_exc()
        return jsonify({"error": f"Server error during code execution: {e}", "stdout": "", "resultRepr": None, "traceback": tb}), 500


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'ok'})


@app.route('/api/log/turn', methods=['POST'])
def log_turn():
    """Persist one dialogue turn (user question + LLM response + masked parts)."""
    try:
        data = request.json or {}
        session_id = str(data.get('sessionId', '')).strip()
        if not session_id:
            return jsonify({'error': 'sessionId is required'}), 400

        safe_sid = _safe_session_id(session_id)
        session_dir = os.path.join(LOG_DIR, 'sessions', safe_sid)
        _append_jsonl(os.path.join(session_dir, 'dialogue_turns.jsonl'), data)
        return jsonify({'status': 'ok'})
    except Exception as e:
        return jsonify({'error': f'log error: {str(e)}'}), 500


@app.route('/api/log/scratch', methods=['POST'])
def log_scratch():
    """Persist scratch-off mouse/touch trajectory for a single masked element interaction."""
    try:
        data = request.json or {}
        session_id = str(data.get('sessionId', '')).strip()
        mask_id = str(data.get('maskId', '')).strip()
        if not session_id or not mask_id:
            return jsonify({'error': 'sessionId and maskId are required'}), 400

        safe_sid = _safe_session_id(session_id)
        session_dir = os.path.join(LOG_DIR, 'sessions', safe_sid)
        _append_jsonl(os.path.join(session_dir, 'scratch_events.jsonl'), data)
        return jsonify({'status': 'ok'})
    except Exception as e:
        return jsonify({'error': f'log error: {str(e)}'}), 500


@app.route('/api/log/study_start', methods=['POST'])
def log_study_start():
    """Persist the chosen study mode (1–4) and its concrete phase combination."""
    try:
        data = request.json or {}
        session_id = str(data.get('sessionId', '')).strip()
        if not session_id:
            return jsonify({'error': 'sessionId is required'}), 400

        safe_sid = _safe_session_id(session_id)
        session_dir = os.path.join(LOG_DIR, 'sessions', safe_sid)
        _append_jsonl(os.path.join(session_dir, 'events.jsonl'), {
            **data,
            'eventType': 'study_start',
        })
        return jsonify({'status': 'ok'})
    except Exception as e:
        return jsonify({'error': f'log error: {str(e)}'}), 500


@app.route('/api/log/event', methods=['POST'])
def log_event():
    """Persist a generic client-side event for later analysis."""
    try:
        data = request.json or {}
        session_id = str(data.get('sessionId', '')).strip()
        if not session_id:
            return jsonify({'error': 'sessionId is required'}), 400

        safe_sid = _safe_session_id(session_id)
        session_dir = os.path.join(LOG_DIR, 'sessions', safe_sid)
        _append_jsonl(os.path.join(session_dir, 'events.jsonl'), data)
        return jsonify({'status': 'ok'})
    except Exception as e:
        return jsonify({'error': f'log error: {str(e)}'}), 500


@app.route('/api/log/quiz', methods=['POST'])
def log_quiz():
    """Persist a quiz submission (answers + score) for one phase."""
    try:
        data = request.json or {}
        session_id = str(data.get('sessionId', '')).strip()
        if not session_id:
            return jsonify({'error': 'sessionId is required'}), 400

        safe_sid = _safe_session_id(session_id)
        session_dir = os.path.join(LOG_DIR, 'sessions', safe_sid)
        _append_jsonl(os.path.join(session_dir, 'quiz_submissions.jsonl'), data)
        return jsonify({'status': 'ok'})
    except Exception as e:
        return jsonify({'error': f'log error: {str(e)}'}), 500


@app.route('/api/log/self_explanation_questions', methods=['POST'])
def log_self_explanation_questions():
    """Persist (but do not display) the preset self-explanation questions for Proof A/C."""
    try:
        data = request.json or {}
        proof_a = data.get('proofA', [])
        proof_c = data.get('proofC', [])

        if not isinstance(proof_a, list) or not isinstance(proof_c, list):
            return jsonify({'error': 'proofA and proofC must be arrays'}), 400

        payload = {
            'eventType': 'self_explanation_questions_export',
            'sessionId': (str(data.get('sessionId', '')).strip() or None),
            'proofA': proof_a,
            'proofC': proof_c,
        }

        # Append-only for audit.
        _append_jsonl(os.path.join(LOG_DIR, 'self_explanation_questions.jsonl'), payload)

        # Latest snapshot for convenience.
        _write_json_atomic(os.path.join(LOG_DIR, 'self_explanation_questions_latest.json'), payload)

        # Print to backend log for quick copy/paste.
        def _fmt(q):
            try:
                if isinstance(q, dict):
                    return str(q.get('text', q))
                return str(q)
            except Exception:
                return ''

        print('=== Self-Explanation Questions (export) ===', flush=True)
        print(f"Proof A: {len(proof_a)}", flush=True)
        for i, q in enumerate(proof_a, 1):
            print(f"A{i}. {_fmt(q)}", flush=True)
        print(f"Proof C: {len(proof_c)}", flush=True)
        for i, q in enumerate(proof_c, 1):
            print(f"C{i}. {_fmt(q)}", flush=True)
        print('=== End Self-Explanation Questions ===', flush=True)

        return jsonify({'status': 'ok'})
    except Exception as e:
        return jsonify({'error': f'log error: {str(e)}'}), 500


# ==========================================
# Researcher tools: review mask positions
# ==========================================


@app.route('/api/review/sessions', methods=['GET'])
def review_list_sessions():
    """List available session ids for researcher review UI."""
    try:
        sessions_root = os.path.join(LOG_DIR, 'sessions')
        if not os.path.isdir(sessions_root):
            return jsonify({'sessions': []})

        sessions = []
        for name in os.listdir(sessions_root):
            path = os.path.join(sessions_root, name)
            if not os.path.isdir(path):
                continue
            # basic metadata for UI ordering
            newest = os.path.getmtime(path)
            for fn in os.listdir(path):
                fp = os.path.join(path, fn)
                try:
                    newest = max(newest, os.path.getmtime(fp))
                except FileNotFoundError:
                    pass
            sessions.append({'sessionId': name, 'lastModified': datetime.fromtimestamp(newest, timezone.utc).isoformat()})

        sessions.sort(key=lambda x: x.get('lastModified') or '', reverse=True)
        return jsonify({'sessions': sessions})
    except Exception as e:
        return jsonify({'error': f'review error: {str(e)}'}), 500


@app.route('/api/review/session/<session_id>/turns', methods=['GET'])
def review_get_turns(session_id):
    """Load dialogue turns for a session (for mask position checks)."""
    try:
        safe_sid = _safe_session_id(session_id)
        session_dir = os.path.join(LOG_DIR, 'sessions', safe_sid)
        turns_path = os.path.join(session_dir, 'dialogue_turns.jsonl')
        turns = _read_jsonl(turns_path)
        return jsonify({'sessionId': safe_sid, 'turns': turns})
    except Exception as e:
        return jsonify({'error': f'review error: {str(e)}'}), 500


@app.route('/api/review/session/<session_id>/reviews', methods=['GET'])
def review_get_reviews(session_id):
    """Load existing mask reviews for a session (for comparison across reviewers)."""
    try:
        safe_sid = _safe_session_id(session_id)
        latest_path = os.path.join(REVIEW_DIR, safe_sid, 'mask_reviews_latest.json')
        latest = _read_json(latest_path)

        # Back-compat: if latest store doesn't exist yet, fall back to jsonl.
        if not latest:
            reviews_path = os.path.join(REVIEW_DIR, safe_sid, 'mask_reviews.jsonl')
            reviews = _read_jsonl(reviews_path)
            return jsonify({'sessionId': safe_sid, 'reviews': reviews})

        # Flatten latest structure to a list of review records.
        out: list[dict] = []
        for reviewer_id, by_item in latest.items():
            if not isinstance(by_item, dict):
                continue
            for item_key, rec in by_item.items():
                if not isinstance(rec, dict):
                    continue
                r = dict(rec)
                r.setdefault('sessionId', safe_sid)
                r.setdefault('reviewerId', reviewer_id)
                r.setdefault('_key', item_key)
                out.append(r)

        return jsonify({'sessionId': safe_sid, 'reviews': out})
    except Exception as e:
        return jsonify({'error': f'review error: {str(e)}'}), 500


@app.route('/api/review/session/<session_id>/reviews', methods=['POST'])
def review_post_review(session_id):
    """Append one reviewer decision (agree/disagree) for one mask sentence (preferred) or one whole turn (legacy)."""
    try:
        safe_sid = _safe_session_id(session_id)
        data = request.json or {}

        reviewer_id = str(data.get('reviewerId', '')).strip()[:128]
        decision = str(data.get('decision', '')).strip().lower()
        turn_index = data.get('turnIndex', None)
        mask_index = data.get('maskIndex', None)
        masked_text = data.get('maskedText', None)

        if not reviewer_id:
            return jsonify({'error': 'reviewerId is required'}), 400
        if decision not in ('agree', 'disagree'):
            return jsonify({'error': 'decision must be agree or disagree'}), 400
        if turn_index is None:
            return jsonify({'error': 'turnIndex is required'}), 400

        # Sentence-level review is preferred. If maskIndex is provided, validate it.
        if mask_index is not None:
            try:
                mask_index = int(mask_index)
            except Exception:
                return jsonify({'error': 'maskIndex must be an integer'}), 400
            if mask_index < 0:
                return jsonify({'error': 'maskIndex must be >= 0'}), 400
        if masked_text is not None:
            masked_text = str(masked_text)

        payload = {
            'sessionId': safe_sid,
            'reviewerId': reviewer_id,
            'decision': decision,
            'turnIndex': turn_index,
            'maskIndex': mask_index,
            'maskedText': masked_text,
            # Optional metadata to simplify later analysis
            'proofId': data.get('proofId', None),
            'phaseIndex': data.get('phaseIndex', None),
            'conditionId': data.get('conditionId', None),
            'studyMode': data.get('studyMode', None),
            'interactive': data.get('interactive', None),
            'clientTs': data.get('clientTs', None) or datetime.now(timezone.utc).isoformat(),
        }

        # Upsert: keep ONLY ONE label per (reviewerId, turnIndex, maskIndex).
        # This makes per-sentence labels clean for analysis and allows updating.
        out_dir = os.path.join(REVIEW_DIR, safe_sid)
        os.makedirs(out_dir, exist_ok=True)

        latest_path = os.path.join(out_dir, 'mask_reviews_latest.json')
        latest = _read_json(latest_path)
        by_reviewer = latest.get(reviewer_id)
        if not isinstance(by_reviewer, dict):
            by_reviewer = {}

        item_key = f"{turn_index}::{'turn' if mask_index is None else str(mask_index)}"
        by_reviewer[item_key] = payload
        latest[reviewer_id] = by_reviewer
        _write_json_atomic(latest_path, latest)

        return jsonify({'status': 'ok', 'key': item_key})
    except Exception as e:
        return jsonify({'error': f'review error: {str(e)}'}), 500


# ==========================================
# Frontend static serving (single-port mode)
# ==========================================

@app.route('/', methods=['GET'])
def serve_index():
    return send_from_directory(APP_DIR, 'index.html')


@app.route('/index.html', methods=['GET'])
def serve_index_explicit():
    return send_from_directory(APP_DIR, 'index.html')


@app.route('/css/<path:filename>', methods=['GET'])
def serve_css(filename):
    return send_from_directory(os.path.join(APP_DIR, 'css'), filename)


@app.route('/js/<path:filename>', methods=['GET'])
def serve_js(filename):
    return send_from_directory(os.path.join(APP_DIR, 'js'), filename)


@app.route('/<path:filename>', methods=['GET'])
def serve_misc(filename):
    # Best-effort static file serving for other top-level assets.
    # Avoid overlapping with API routes.
    if filename.startswith('api/'):
        return jsonify({'error': 'Not found'}), 404
    return send_from_directory(APP_DIR, filename)

if __name__ == '__main__':
    # Single-port mode: serve frontend + backend on the same port.
    # Default to 8000 so teammates only need to forward one port.
    port = int(os.getenv('PORT', 8000))

    # Flask debug/reloader can restart the process (changing PIDs). Make it configurable.
    # Default stays True to match existing behavior, but you can set FLASK_DEBUG=0 to disable.
    flask_debug_raw = os.getenv('FLASK_DEBUG', '1').strip().lower()
    flask_debug = flask_debug_raw not in ('0', 'false', 'no', 'off')

    app.run(host='0.0.0.0', port=port, debug=flask_debug)

