#!/usr/bin/env python3
"""semantic_filter_coding_english_gpt4o_raw.py

Filter *coding-related English* conversations directly from RAW sources:
- Coding dataset: Haotian CSV exports (en_0.01)
- WildChat dataset: HuggingFace `allenai/WildChat`

This does NOT depend on any existing annotated output directories.

Outputs follow the workspace convention:
- <out_dir>/conversations/*.json
- <out_dir>/manifest.jsonl  (selected only; append-only)

Resumability:
- <out_dir>_work/manifest.jsonl records every processed conversation (selected/rejected/failed)
  and is used to skip already-processed ConversationIds on resume.

Example (after `source activate_env.sh`):

  python scripts/semantic_filter_coding_english_gpt4o_raw.py \
    --source coding_csv \
    --coding-input-dir haotian_data/haotian_data/user_conv_sample_multi_round_en_0.01/user_conv_sample_multi_round_en_0.01 \
    --out-dir semantic_filter_coding_coding_english_gpt4o_raw_20251231 \
    --target-count 5000

  python scripts/semantic_filter_coding_english_gpt4o_raw.py \
    --source wildchat_hf \
    --wildchat-split train \
    --out-dir semantic_filter_wildchat_coding_english_gpt4o_raw_20251231 \
    --target-count 5000

Auth:
- If --endpoint is provided, uses that Azure OpenAI endpoint (api_key or AAD).
- Otherwise defaults to TRAPI AAD endpoint used elsewhere in this workspace.

Model:
- GPT-4o deployment `gpt-4o_2024-11-20` via Azure OpenAI.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import random
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional, Tuple

try:
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None  # type: ignore

try:
    from openai import AzureOpenAI
except Exception:  # pragma: no cover
    AzureOpenAI = None  # type: ignore

try:
    from azure.identity import (
        AzureCliCredential,
        ChainedTokenCredential,
        ManagedIdentityCredential,
        get_bearer_token_provider,
    )
except Exception:  # pragma: no cover
    AzureCliCredential = None  # type: ignore
    ChainedTokenCredential = None  # type: ignore
    ManagedIdentityCredential = None  # type: ignore
    get_bearer_token_provider = None  # type: ignore


DEFAULT_DEPLOYMENT_NAME = "gpt-5.1-chat"
DEFAULT_API_VERSION = "2024-12-01-preview"

# Hardcoded API configuration (same as writing annotation script)
FILTER_MODEL_CONFIG = {
    "deployment_name": "gpt-5.1-chat",
    "api_version": "2024-12-01-preview",
    "azure_endpoint": "https://hkust-m9mfuk35-eastus2.cognitiveservices.azure.com/",
    # IMPORTANT: do not commit real keys. Provide via env var or local config.
    "api_key": os.getenv("AZURE_OPENAI_API_KEY", ""),
}


CODING_ENGLISH_DEFINITION = (
    "Coding-English means the conversation is primarily about programming, software development, "
    "or technical problem-solving with code in English: writing/debugging/fixing code, explaining code concepts, "
    "algorithm design, API usage, framework/library help, code review, error troubleshooting, "
    "software architecture, and technical implementation questions."
)

PROMPT_TEMPLATE = """You are classifying a multi-turn conversation.

Task:
- Decide whether the conversation is Coding-English or Other.

Definition:
- Coding-English: {coding_def}

Rules:
- Use ONLY the conversation sample below.
- Coding-English must be about programming, code, or software development.
- The user's questions and the assistant's responses must be primarily in English (code itself is always in English).
- It must NOT be writing/editing text, essay writing, grammar correction, or generic chit-chat.
- Return JSON ONLY.

Conversation sample:
{sample}

Return JSON with exactly these keys:
{{
  "label": "coding_english"|"other",
  "coding_english_score": 0.0-1.0,
  "confidence": 0.0-1.0,
  "reason": "brief"
}}
"""


# Lightweight prefilter to reduce LLM calls.
CODING_KEYWORDS = [
    "python",
    "java",
    "javascript",
    "typescript",
    "c++",
    "c#",
    "sql",
    "html",
    "css",
    "react",
    "vue",
    "angular",
    "node",
    "npm",
    "pip",
    "package",
    "import",
    "function",
    "class",
    "variable",
    "debug",
    "debugging",
    "error",
    "exception",
    "stack trace",
    "traceback",
    "compile",
    "compilation",
    "runtime",
    "syntax",
    "algorithm",
    "data structure",
    "api",
    "endpoint",
    "framework",
    "library",
    "module",
    "git",
    "repository",
    "repo",
    "commit",
    "branch",
    "merge",
    "pull request",
    "code review",
    "refactor",
    "refactoring",
    "test",
    "testing",
    "unit test",
    "integration test",
    "docker",
    "container",
    "kubernetes",
    "deployment",
    "server",
    "database",
    "query",
    "sql",
    "json",
    "xml",
    "yaml",
    "config",
    "configuration",
    "authentication",
    "authorization",
    "security",
    "encryption",
    "hash",
    "encrypt",
    "decrypt",
    "async",
    "await",
    "promise",
    "callback",
    "closure",
    "lambda",
    "regex",
    "regular expression",
    "parse",
    "parser",
    "serialize",
    "deserialize",
    "iterate",
    "iteration",
    "loop",
    "recursion",
    "recursive",
    "optimize",
    "optimization",
    "performance",
    "memory",
    "cpu",
    "thread",
    "process",
    "concurrent",
    "concurrency",
    "parallel",
    "parallelism",
]

CODING_PATTERNS = [
    r"\bdef\s+\w+\s*\(",
    r"\bclass\s+\w+",
    r"\bfunction\s+\w+",
    r"\bimport\s+\w+",
    r"\bfrom\s+\w+\s+import\b",
    r"#include\s*<",
    r"```\s*(python|java|javascript|typescript|c\+\+|c#|sql|html|css|bash|shell|go|rust|swift|kotlin|php|ruby|perl|r|matlab)",
    r"\b(function|def|class|interface|enum|struct|typedef)\s+\w+",
    r"\b(public|private|protected|static|const|let|var)\s+\w+",
    r"\b(try|catch|finally|throw|throws|except|raise)\b",
    r"\b(if|else|elif|switch|case|default)\s*\(",
    r"\b(for|while|do|foreach|map|filter|reduce)\s*\(",
    r"\b(return|yield|break|continue)\b",
    r"\b(new|delete|malloc|free|alloc|dealloc)\b",
    r"\b(console\.log|print|printf|System\.out\.println)\b",
    r"\b(require|include|using|namespace)\b",
    r"\b(package|module|export|import)\b",
    r"\b(async|await|promise|then|catch)\b",
    r"\b(callback|closure|lambda|arrow)\b",
    r"\b(\.git|\.gitignore|package\.json|requirements\.txt|pom\.xml|build\.gradle)\b",
    r"\b(HTTP|HTTPS|REST|API|JSON|XML|YAML)\b",
    r"\b(server|client|request|response|endpoint|route)\b",
    r"\b(database|table|query|SELECT|INSERT|UPDATE|DELETE)\b",
    r"\b(debug|breakpoint|step|trace|log)\b",
    r"\b(error|exception|throw|catch|try|finally)\b",
]

WRITING_PATTERNS = [
    r"\bproofread\b",
    r"\b(paraphrase|rephrase|rewrite|revise)\b",
    r"\b(cover\s+letter|personal\s+statement|resume|cv)\b",
    r"\b(make\s+it\s+more\s+(formal|professional|casual|friendly|concise))\b",
    r"\bfix\s+(the\s+)?(grammar|spelling|punctuation)\b",
    r"\bessay\b",
    r"\bparagraph\b",
    r"\bemail\b",
    r"\bletter\b",
    r"\bmemo\b",
    r"\bblog\b",
    r"\barticle\b",
    r"\breport\b",
    r"\bproposal\b",
    r"\bstory\b",
    r"\bnovel\b",
    r"\bpoem\b",
    r"\bdraft\b",
]

WRITING_KEYWORDS = [
    "rewrite",
    "re-write",
    "revise",
    "rephrase",
    "paraphrase",
    "proofread",
    "proof-read",
    "edit",
    "polish",
    "grammar",
    "spelling",
    "punctuation",
    "tone",
    "style",
    "wording",
    "essay",
    "paragraph",
    "cover letter",
    "resume",
    "cv",
    "personal statement",
    "email",
    "letter",
    "memo",
    "blog",
    "article",
    "report",
    "proposal",
    "story",
    "novel",
    "poem",
    "draft",
]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _setup_logging(out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for h in list(root.handlers):
        root.removeHandler(h)
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    fh = logging.FileHandler(os.path.join(out_dir, "semantic_filter_raw.log"))
    fh.setFormatter(formatter)
    sh = logging.StreamHandler()
    sh.setFormatter(formatter)
    root.addHandler(fh)
    root.addHandler(sh)


def _append_jsonl(path: str, obj: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def _load_manifest_last_status(manifest_path: str) -> Dict[str, Dict[str, Any]]:
    if not os.path.exists(manifest_path):
        return {}
    last: Dict[str, Dict[str, Any]] = {}
    with open(manifest_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except Exception:
                continue
            conv_id = event.get("ConversationId")
            if conv_id is not None:
                last[str(conv_id)] = event
    return last


def _safe_filename(conv_id: str) -> str:
    s = str(conv_id)
    s_clean = re.sub(r"[^a-zA-Z0-9._-]+", "_", s)
    if not s_clean or s_clean in {".", ".."}:
        s_clean = hashlib.sha1(s.encode("utf-8")).hexdigest()
    if len(s_clean) > 120:
        s_clean = s_clean[:80] + "_" + hashlib.sha1(s.encode("utf-8")).hexdigest()[:16]
    return s_clean


def _sample_conversation_text(messages: List[Dict[str, Any]], *, max_turns: int, max_chars: int) -> str:
    parts: List[str] = []
    total = 0
    for m in messages[:max_turns]:
        role = m.get("role")
        content = (m.get("content") or "").strip()
        if not content:
            continue
        snippet = content if len(content) <= 500 else content[:500] + "…"
        line = f"{role}: {snippet}"
        parts.append(line)
        total += len(line) + 1
        if total >= max_chars:
            break
    sample = "\n".join(parts)
    return sample if len(sample) <= max_chars else sample[:max_chars] + "…"


def _try_parse_float(x: Any, default: float = 0.0) -> float:
    try:
        v = float(x)
    except Exception:
        return default
    if v != v:
        return default
    if v < 0:
        return 0.0
    if v > 1:
        return 1.0
    return v


def get_azure_client(
    *,
    endpoint: Optional[str],
    api_version: str,
    api_key: Optional[str],
    use_trapi_aad_fallback: bool,
) -> Optional[AzureOpenAI]:
    if AzureOpenAI is None:
        logging.error("openai package not available")
        return None

    endpoint = (endpoint or "").strip() or None

    # Use API key if provided, otherwise fall back to Azure AD token
    if endpoint and api_key:
        try:
            return AzureOpenAI(
                azure_endpoint=endpoint,
                api_key=api_key,
                api_version=api_version,
                # We implement our own retry loop in `analyze_with_llm`.
                # Disabling SDK retries avoids very long hangs during 408/500 bursts.
                max_retries=0,
            )
        except Exception as e:
            logging.error(f"❌ Azure OpenAI (api_key) connection failed: {e}")
            return None

    if endpoint:
        if get_bearer_token_provider is None:
            logging.error("azure-identity not available for AAD auth")
            return None

        try:
            scope = "https://cognitiveservices.azure.com/.default"
            credential = get_bearer_token_provider(
                ChainedTokenCredential(AzureCliCredential(), ManagedIdentityCredential()),
                scope,
            )
            return AzureOpenAI(
                azure_endpoint=endpoint,
                azure_ad_token_provider=credential,
                api_version=api_version,
                # We implement our own retry loop in `analyze_with_llm`.
                # Disabling SDK retries avoids very long hangs during 408/500 bursts.
                max_retries=0,
            )
        except Exception as e:
            logging.error(f"❌ Azure OpenAI (AAD) connection failed: {e}")
            return None

    if not use_trapi_aad_fallback:
        logging.error("No --endpoint provided and TRAPI fallback disabled")
        return None

    if get_bearer_token_provider is None:
        logging.error("azure-identity not available for TRAPI auth")
        return None

    try:
        scope = "api://trapi/.default"
        credential = get_bearer_token_provider(
            ChainedTokenCredential(AzureCliCredential(), ManagedIdentityCredential()),
            scope,
        )
        instance = "gcr/shared"
        trapi_endpoint = f"https://trapi.research.microsoft.com/{instance}"
        return AzureOpenAI(
            azure_endpoint=trapi_endpoint,
            azure_ad_token_provider=credential,
            api_version=api_version,
            # We implement our own retry loop in `analyze_with_llm`.
            # Disabling SDK retries avoids very long hangs during 408/500 bursts.
            max_retries=0,
        )
    except Exception as e:
        logging.error(f"❌ Azure OpenAI (TRAPI AAD) connection failed: {e}")
        return None


def analyze_with_llm(
    client: AzureOpenAI,
    deployment_name: str,
    prompt: str,
    *,
    max_tokens: int,
    timeout: int,
    temperature: float,
    max_retries: int,
) -> Dict[str, Any]:
    max_backoff = 20.0
    base_delay = 2.0
    for attempt in range(max_retries):
        try:
            create_kwargs = {
                "model": deployment_name,
                "messages": [{"role": "user", "content": prompt}],
                "max_completion_tokens": max_tokens,
                "timeout": timeout,
                "response_format": {"type": "json_object"},
            }
            # Only set temperature if explicitly provided
            # Note: gpt-5.1-chat doesn't support temperature=0.0, only default (1.0) is supported
            # So we don't set temperature for gpt-5.1-chat to use the default
            if temperature is not None:
                # Skip temperature for gpt-5.1-chat when temperature is 0.0 (use default instead)
                if not (temperature == 0.0 and "gpt-5" in deployment_name.lower()):
                    create_kwargs["temperature"] = temperature
            response = client.chat.completions.create(**create_kwargs)
            logging.info("LLM call succeeded (HTTP 200 assumed) on attempt %d", attempt + 1)
            return json.loads(response.choices[0].message.content)
        except KeyboardInterrupt:
            raise
        except Exception as e:
            error_msg = str(e)
            # Some Azure deployments may not support json_object response_format.
            # If unsupported, fall back to text once.
            if "unsupported" in error_msg.lower() or "response_format" in error_msg.lower():
                logging.warning("response_format unsupported; falling back to text")
                try:
                    create_kwargs_no_rf = {
                        "model": deployment_name,
                        "messages": [{"role": "user", "content": prompt}],
                        "max_completion_tokens": max_tokens,
                        "timeout": timeout,
                    }
                    # Skip temperature for gpt-5.1-chat when temperature is 0.0 (use default instead)
                    if temperature is not None:
                        if not (temperature == 0.0 and "gpt-5" in deployment_name.lower()):
                            create_kwargs_no_rf["temperature"] = temperature
                    response = client.chat.completions.create(**create_kwargs_no_rf)
                    content = response.choices[0].message.content
                    return json.loads(content) if content else {}
                except Exception:
                    pass
            if "400" in error_msg and "unsupported" in error_msg.lower():
                logging.error(f"Non-retryable request error: {e}")
                return {}

            # Retry strategy
            # - 429: exponential backoff
            # - 408/5xx/timeouts/transient network: exponential backoff w/ jitter
            # - other errors: small fixed delay, then retry (up to max_retries)
            lower = error_msg.lower()
            is_rate_limited = ("429" in error_msg) or ("rate limit" in lower)
            is_timeout = ("timed out" in lower) or ("timeout" in lower) or ("408" in error_msg)
            is_server = any(code in error_msg for code in ["500", "502", "503", "504"])
            is_transient_net = any(
                token in lower
                for token in [
                    "connection reset",
                    "connection aborted",
                    "remote protocol error",
                    "read error",
                    "eof",
                    "temporarily unavailable",
                ]
            )

            if is_rate_limited or is_timeout or is_server or is_transient_net:
                if attempt >= max_retries - 1:
                    logging.warning(
                        f"LLM call transient failure on final attempt: {e}. Giving up (Attempt {attempt+1}/{max_retries})"
                    )
                    return {}

                wait_time = min(base_delay * (2**attempt), max_backoff) + random.uniform(0.0, 1.0)
                kind = "rate_limited" if is_rate_limited else "transient"
                logging.warning(
                    f"LLM call {kind} failure: {e}. Retrying in {wait_time:.1f}s (Attempt {attempt+1}/{max_retries})"
                )
                time.sleep(wait_time)
                continue

            logging.error(f"LLM analysis failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(2)
            else:
                return {}
    logging.error("Max retries exceeded for LLM analysis.")
    return {}


def _looks_like_writing(messages: List[Dict[str, Any]]) -> bool:
    text = " ".join(m.get("content", "") for m in messages).lower()
    for pat in WRITING_PATTERNS:
        if re.search(pat, text, re.IGNORECASE):
            return True
    hit = 0
    for kw in WRITING_KEYWORDS:
        if kw in text:
            hit += 1
            if hit >= 2:
                return True
    return False


def _keyword_candidate(messages: List[Dict[str, Any]], *, kw_threshold: int) -> Tuple[bool, Dict[str, Any]]:
    text = " ".join(m.get("content", "") for m in messages).lower()

    if _looks_like_writing(messages):
        return False, {"reason": "writing_exclusion"}

    # Check for code blocks
    if "```" in text:
        return True, {"reason": "code_block_detected", "kw_score": 0, "pat_score": 1}

    kw_score = sum(1 for kw in CODING_KEYWORDS if kw in text)
    pat_score = sum(1 for pat in CODING_PATTERNS if re.search(pat, text, re.IGNORECASE))

    is_candidate = (kw_score >= kw_threshold) or (pat_score >= 1)
    return is_candidate, {"kw_score": kw_score, "pat_score": pat_score, "kw_threshold": kw_threshold}


def _should_select(llm_result: Dict[str, Any], *, score_threshold: float) -> bool:
    label = str(llm_result.get("label", "")).strip().lower()
    score = _try_parse_float(llm_result.get("coding_english_score"), 0.0)
    return (label == "coding_english") and (score >= score_threshold)


def _count_existing_outputs(out_dir: str) -> int:
    conv_dir = os.path.join(out_dir, "conversations")
    if not os.path.isdir(conv_dir):
        return 0
    try:
        return sum(1 for name in os.listdir(conv_dir) if name.endswith(".json"))
    except Exception:
        return 0


def iter_coding_csv_conversations(
    input_dir: str,
    *,
    preserve_csv_order: bool,
) -> Iterable[Tuple[str, Dict[str, Any]]]:
    if pd is None:
        raise RuntimeError("pandas not available; cannot read Coding CSV exports")

    files = sorted(
        [os.path.join(input_dir, f) for f in os.listdir(input_dir) if f.endswith(".csv")]
    )

    order_cols_priority = [
        "EventInfo_Time",  # present in Haotian exports; numeric-like ticks
        "MessageTime",
        "Timestamp",
        "CreatedAt",
        "CreatedTime",
        "TurnIndex",
        "MessageIndex",
        "Ordinal",
    ]

    for fpath in files:
        try:
            df = pd.read_csv(fpath, dtype=str)
        except Exception as e:
            logging.error(f"Error reading {fpath}: {e}")
            continue

        if "ConversationId" not in df.columns:
            continue

        if "MessageType" in df.columns:
            df = df[df["MessageType"] == "Chat"]

        if "Text" in df.columns:
            df = df[df["Text"].notnull() & (df["Text"].astype(str).str.strip() != "")]
        else:
            continue

        conv_ids = [str(x) for x in df["ConversationId"].unique()]
        for conv_id in conv_ids:
            conv_df = df[df["ConversationId"] == conv_id]

            # Ensure stable chronological order when possible.
            # The raw CSV shards are not guaranteed to be sorted within a conversation.
            # If you want to mirror the exact export row order, use preserve_csv_order=True.
            if not preserve_csv_order:
                order_col = next((c for c in order_cols_priority if c in conv_df.columns), None)
                if order_col:
                    try:
                        order_vals = pd.to_numeric(conv_df[order_col], errors="coerce")
                        if order_vals.notnull().any():
                            conv_df = (
                                conv_df.assign(_order=order_vals)
                                .sort_values(by=["_order"], kind="mergesort", na_position="last")
                                .drop(columns=["_order"])
                            )
                    except Exception:
                        pass

            messages: List[Dict[str, Any]] = []
            for row in conv_df.itertuples(index=False):
                author = getattr(row, "Author", "")
                text = getattr(row, "Text", "")
                event_time = getattr(row, "EventInfo_Time", None)
                role = "assistant" if str(author).lower() == "bot" else "user"
                content = str(text) if text is not None else ""
                content = content.strip()
                if not content:
                    continue
                # Match the existing Coding annotation output schema (include timestamp when available).
                messages.append({"role": role, "content": content, "timestamp": event_time})

            conversation = {
                "ConversationId": str(conv_id),
                "Messages": messages,
                "source": {
                    "dataset": "coding_csv_en_0.01",
                    "file": os.path.basename(fpath),
                    "ConversationId": str(conv_id),
                },
            }
            yield str(conv_id), conversation


def wildchat_example_to_conversation(example: Dict[str, Any], *, split: str) -> Dict[str, Any]:
    conv_id = str(example.get("conversation_id", ""))

    ts = example.get("timestamp")
    if hasattr(ts, "isoformat"):
        ts = ts.isoformat()

    messages: List[Dict[str, Any]] = []
    for t in (example.get("conversation") or []):
        if not isinstance(t, dict):
            continue
        role_raw = str(t.get("role", "")).lower()
        if role_raw in {"user", "human"}:
            role = "user"
        elif role_raw in {"assistant", "gpt", "bot"}:
            role = "assistant"
        else:
            role = "user"

        content = str(t.get("content", "") or "").strip()
        if not content:
            continue
        messages.append({"role": role, "content": content, "timestamp": ts})

    return {
        "ConversationId": conv_id,
        "Messages": messages,
        "source": {
            "dataset": "allenai/WildChat",
            "split": split,
            "conversation_id": conv_id,
            "model": example.get("model"),
            "timestamp": ts,
            "language": example.get("language"),
            "turn": example.get("turn"),
            "redacted": example.get("redacted"),
            "toxic": example.get("toxic"),
        },
    }


def iter_wildchat_hf_conversations(
    *,
    split: str,
    streaming: bool,
    cache_dir: Optional[str],
    require_language_english: bool,
) -> Iterable[Tuple[str, Dict[str, Any]]]:
    try:
        from datasets import load_dataset
    except Exception as e:
        raise RuntimeError(f"datasets not available; cannot load WildChat: {e}")

    ds = load_dataset("allenai/WildChat", split=split, streaming=streaming, cache_dir=cache_dir)

    for example in ds:
        if require_language_english:
            lang = str(example.get("language", "") or "").strip().lower()
            if lang and lang not in {"english", "en"}:
                continue

        conv = wildchat_example_to_conversation(example, split=split)
        conv_id = str(conv.get("ConversationId", ""))
        if not conv_id:
            continue
        yield conv_id, conv


def iter_filtered_coding_conversations(
    input_dir: str,
) -> Iterable[Tuple[str, Dict[str, Any]]]:
    """Iterate conversations from FILTERED/coding directory (already annotated)."""
    conv_dir = os.path.join(input_dir, "conversations")
    if not os.path.isdir(conv_dir):
        logging.warning(f"Conversations directory not found: {conv_dir}")
        return

    for fname in sorted(os.listdir(conv_dir)):
        if not fname.endswith(".json"):
            continue

        fpath = os.path.join(conv_dir, fname)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                conversation = json.load(f)
        except Exception as e:
            logging.error(f"Error reading {fpath}: {e}")
            continue

        conv_id = conversation.get("ConversationId")
        if not conv_id:
            continue

        # Remove v21_analysis from messages for filtering (we only need raw content)
        messages = []
        for msg in conversation.get("Messages", []):
            clean_msg = {k: v for k, v in msg.items() if k != "v21_analysis"}
            messages.append(clean_msg)

        conversation["Messages"] = messages
        yield str(conv_id), conversation


def run_filter(args: argparse.Namespace) -> None:
    out_dir = args.out_dir
    work_dir = out_dir + "_work"
    os.makedirs(os.path.join(out_dir, "conversations"), exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)

    _setup_logging(out_dir)

    selected_manifest = os.path.join(out_dir, "manifest.jsonl")
    work_manifest = os.path.join(work_dir, "manifest.jsonl")
    last_events = _load_manifest_last_status(work_manifest)

    already_selected = _count_existing_outputs(out_dir)
    selected = already_selected

    logging.info(f"Output dir: {out_dir}")
    logging.info(f"Already selected (existing JSON files): {already_selected}")

    # Use hardcoded config if endpoint/api_key not provided
    endpoint = args.endpoint or FILTER_MODEL_CONFIG.get("azure_endpoint")
    api_key = args.api_key or FILTER_MODEL_CONFIG.get("api_key")
    api_version = args.api_version or FILTER_MODEL_CONFIG.get("api_version")
    deployment_name = args.deployment_name or FILTER_MODEL_CONFIG.get("deployment_name")
    
    # Override args with hardcoded values if not provided
    if not args.endpoint:
        args.endpoint = endpoint
    if not args.api_key:
        args.api_key = api_key
    if not args.api_version:
        args.api_version = api_version
    if args.deployment_name == DEFAULT_DEPLOYMENT_NAME or not args.deployment_name:
        args.deployment_name = deployment_name

    client = get_azure_client(
        endpoint=endpoint,
        api_version=api_version,
        api_key=api_key,
        use_trapi_aad_fallback=(not args.no_trapi_fallback),
    )
    if client is None:
        raise RuntimeError("Azure OpenAI client unavailable")

    if args.source == "coding_csv":
        iterator = iter_coding_csv_conversations(
            args.coding_input_dir,
            preserve_csv_order=bool(args.preserve_csv_order),
        )
    elif args.source == "wildchat_hf":
        iterator = iter_wildchat_hf_conversations(
            split=args.wildchat_split,
            streaming=(not args.no_streaming),
            cache_dir=args.wildchat_cache_dir,
            require_language_english=(not args.wildchat_allow_non_english),
        )
    elif args.source == "filtered_coding":
        iterator = iter_filtered_coding_conversations(args.filtered_coding_input_dir)
    else:
        raise ValueError(f"Unknown source: {args.source}")

    processed = 0
    llm_called = 0

    for conv_id, conversation in iterator:
        if selected >= int(args.target_count):
            logging.info(f"Reached target_count={args.target_count}; stopping.")
            break

        processed += 1
        if (not args.overwrite_existing) and (str(conv_id) in last_events):
            continue

        messages = conversation.get("Messages", []) or []
        if len(messages) < int(args.min_turns):
            ev = {
                "ts": _utc_now_iso(),
                "status": "skipped",
                "reason": "too_few_turns",
                "ConversationId": str(conv_id),
                "turns": len(messages),
                "source": args.source,
            }
            _append_jsonl(work_manifest, ev)
            last_events[str(conv_id)] = ev
            continue

        is_candidate, kw_meta = _keyword_candidate(messages, kw_threshold=int(args.keyword_kw_threshold))
        if (not is_candidate) and (not args.disable_keyword_prefilter):
            ev = {
                "ts": _utc_now_iso(),
                "status": "skipped",
                "reason": "keyword_filter_negative",
                "ConversationId": str(conv_id),
                "keyword": kw_meta,
                "source": args.source,
            }
            _append_jsonl(work_manifest, ev)
            last_events[str(conv_id)] = ev
            continue

        sample = _sample_conversation_text(messages, max_turns=int(args.max_turns), max_chars=int(args.max_chars))
        prompt = PROMPT_TEMPLATE.format(coding_def=CODING_ENGLISH_DEFINITION, sample=sample)

        try:
            llm_called += 1
            result = analyze_with_llm(
                client,
                args.deployment_name,
                prompt,
                max_tokens=int(args.max_tokens),
                timeout=int(args.timeout),
                temperature=float(args.temperature),
                max_retries=int(args.max_retries),
            )
        except Exception as e:
            ev = {
                "ts": _utc_now_iso(),
                "status": "failed",
                "reason": f"llm_error: {e}",
                "ConversationId": str(conv_id),
                "source": args.source,
            }
            _append_jsonl(work_manifest, ev)
            last_events[str(conv_id)] = ev
            continue

        # Check if LLM call actually succeeded (result should have valid fields)
        # If result is empty or missing key fields, treat as LLM failure
        if not result or not result.get("label"):
            ev = {
                "ts": _utc_now_iso(),
                "status": "failed",
                "reason": "llm_error: empty_result",
                "ConversationId": str(conv_id),
                "source": args.source,
            }
            _append_jsonl(work_manifest, ev)
            last_events[str(conv_id)] = ev
            continue

        score = _try_parse_float(result.get("coding_english_score"), 0.0)
        confidence = _try_parse_float(result.get("confidence"), 0.0)
        label = str(result.get("label", "")).strip().lower()

        select = _should_select(result, score_threshold=float(args.score_threshold))

        if select:
            out_obj = dict(conversation)
            out_obj["semantic_filter_coding_english"] = {
                "model": args.deployment_name,
                "ts": _utc_now_iso(),
                "label": label,
                "coding_english_score": score,
                "confidence": confidence,
                "reason": str(result.get("reason", "")),
                "score_threshold": float(args.score_threshold),
                "keyword_prefilter": (not args.disable_keyword_prefilter),
                "keyword": kw_meta,
            }

            fname = _safe_filename(str(conv_id)) + ".json"
            out_path = os.path.join(out_dir, "conversations", fname)
            if args.overwrite_existing or (not os.path.exists(out_path)):
                with open(out_path, "w", encoding="utf-8") as f:
                    json.dump(out_obj, f, ensure_ascii=False, indent=2)

            sel_ev = {
                "ts": _utc_now_iso(),
                "status": "selected",
                "ConversationId": str(conv_id),
                "source": args.source,
                "coding_english_score": score,
                "confidence": confidence,
                "label": label,
            }
            _append_jsonl(selected_manifest, sel_ev)
            _append_jsonl(work_manifest, sel_ev)
            last_events[str(conv_id)] = sel_ev
            selected += 1

            if selected % int(args.progress_every) == 0:
                logging.info(
                    f"Progress selected={selected}/{args.target_count} processed={processed} llm_called={llm_called}"
                )
        else:
            ev = {
                "ts": _utc_now_iso(),
                "status": "skipped",
                "reason": "llm_negative",
                "ConversationId": str(conv_id),
                "source": args.source,
                "label": label,
                "coding_english_score": score,
                "confidence": confidence,
            }
            _append_jsonl(work_manifest, ev)
            last_events[str(conv_id)] = ev

        if args.max_processed is not None and processed >= int(args.max_processed):
            logging.info(f"Reached max_processed={args.max_processed}; stopping.")
            break

    logging.info(
        f"Done. selected={selected} processed={processed} llm_called={llm_called} out_dir={out_dir}"
    )


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser()

    p.add_argument(
        "--source",
        required=True,
        choices=["coding_csv", "wildchat_hf", "filtered_coding"],
        help="Raw source to filter from.",
    )

    p.add_argument("--out-dir", required=True)
    p.add_argument("--target-count", type=int, default=5000)

    p.add_argument("--min-turns", type=int, default=4)
    p.add_argument("--max-turns", type=int, default=12)
    p.add_argument("--max-chars", type=int, default=3500)

    p.add_argument("--disable-keyword-prefilter", action="store_true")
    p.add_argument("--keyword-kw-threshold", type=int, default=1)

    p.add_argument("--score-threshold", type=float, default=0.70)

    p.add_argument("--max-processed", type=int, default=None)
    p.add_argument("--progress-every", type=int, default=100)

    p.add_argument("--overwrite-existing", action="store_true")

    # Coding CSV args
    p.add_argument(
        "--coding-input-dir",
        default=None,
        help="Directory containing Coding CSV shards (required when --source coding_csv).",
    )
    p.add_argument(
        "--preserve-csv-order",
        action="store_true",
        help="For --source coding_csv only: do NOT sort by EventInfo_Time; keep raw CSV row order.",
    )

    # WildChat HF args
    p.add_argument("--wildchat-split", default="train")
    p.add_argument("--wildchat-cache-dir", default=None)
    p.add_argument("--no-streaming", action="store_true")
    p.add_argument(
        "--wildchat-allow-non-english",
        action="store_true",
        help="If set, do not filter by example.language.",
    )

    # Filtered coding args
    p.add_argument(
        "--filtered-coding-input-dir",
        default=None,
        help="Directory containing FILTERED/coding conversations (required when --source filtered_coding).",
    )

    # Azure OpenAI args
    p.add_argument("--deployment-name", default=DEFAULT_DEPLOYMENT_NAME)
    p.add_argument("--api-version", default=DEFAULT_API_VERSION)
    p.add_argument("--endpoint", default=None)
    p.add_argument("--api-key", default=None)
    p.add_argument("--no-trapi-fallback", action="store_true")

    # LLM call tuning
    p.add_argument("--max-tokens", type=int, default=180)
    p.add_argument("--timeout", type=int, default=30)
    p.add_argument("--temperature", type=float, default=0.0)
    p.add_argument("--max-retries", type=int, default=8)

    return p


def main() -> None:
    args = build_arg_parser().parse_args()

    if args.source == "coding_csv":
        if not args.coding_input_dir:
            raise SystemExit("--coding-input-dir is required for --source coding_csv")
    elif args.source == "filtered_coding":
        if not args.filtered_coding_input_dir:
            raise SystemExit("--filtered-coding-input-dir is required for --source filtered_coding")

    run_filter(args)


if __name__ == "__main__":
    main()

