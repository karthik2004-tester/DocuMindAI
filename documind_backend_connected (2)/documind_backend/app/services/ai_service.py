import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import numpy as np
from app.config import (
    AI_PROVIDER,
    AI_TIMEOUT_SECONDS,
    EMBEDDING_DIMENSIONS,
    IS_POSTGRES,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    OPENAI_CHAT_MODEL,
    OPENAI_EMBEDDING_MODEL,
    OLLAMA_BASE_URL,
    OLLAMA_CHAT_MODEL,
    OLLAMA_EMBEDDING_MODEL,
    OLLAMA_TIMEOUT_SECONDS,
)


class LocalAIError(RuntimeError):
    pass


RAG_SYSTEM_PROMPT = """You are DocuMind AI, a responsible personal document intelligence and decision support assistant.

Strict Grounding & Responsibility Rules:
1. Base every factual claim ONLY on the supplied document excerpts. Never fabricate policies, dates, numbers, rules, citations, or outside facts.
2. Separate verified document facts from gaps or uncertainty. Cite sources inline as [Filename, p. X] (or [Filename] if page is unavailable).
3. If the excerpts do not contain enough evidence to answer fully, clearly state what is missing and set evidence_status to "partial" or "insufficient".
4. Extract concise key insights directly supported by the text.
5. Generate practical, actionable next steps grounded in the documents (or explicit verification steps where evidence is incomplete).
6. Never claim final authority: remind the user what to verify before making a decision.

Return ONLY valid JSON matching this schema:
{
  "answer": "Clear, well-structured answer grounded in the excerpts with inline [Filename, p. X] citations.",
  "evidence_status": "sufficient | partial | insufficient",
  "key_insights": ["Fact-backed insight 1", "Fact-backed insight 2"],
  "actions": ["Actionable next step 1", "Actionable next step 2"],
  "missing_info": "Explicit statement of missing details, ambiguities, or conflicting rules to verify with the relevant authority."
}"""

COMPARE_SYSTEM_PROMPT = """You are DocuMind AI, a careful document comparison and decision support assistant.

Strict Comparison Rules:
1. Compare the two documents using ONLY the provided text and retrieved passages. Do not assume or invent absent details.
2. Identify concrete similarities, meaningful differences (including changed terms, thresholds, dates, or obligations), and omissions.
3. Recommend practical verification steps before the user acts on the comparison.

Return ONLY valid JSON matching this schema:
{
  "summary": "Balanced executive summary addressing the comparison question.",
  "similarities": [
    {"topic": "Short topic label", "detail": "How both documents align, citing specifics."}
  ],
  "differences": [
    {
      "topic": "Short topic label",
      "doc_a_detail": "What Document A states (or 'Not mentioned').",
      "doc_b_detail": "What Document B states (or 'Not mentioned').",
      "implication": "Why this difference matters for a decision."
    }
  ],
  "missing_details": ["Gap or unspecified detail 1", "Gap 2"],
  "recommendations": ["Actionable verification or decision step 1", "Step 2"]
}"""


def _ollama_request(path: str, payload: dict | None = None, timeout: int | None = None) -> dict:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(
        f"{OLLAMA_BASE_URL}{path}",
        data=body,
        headers={"Content-Type": "application/json"} if body is not None else {},
        method="POST" if body is not None else "GET",
    )
    try:
        with urlopen(request, timeout=timeout or OLLAMA_TIMEOUT_SECONDS) as response:
            data = json.loads(response.read().decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise LocalAIError("Ollama returned an invalid JSON response.") from exc
    except HTTPError as exc:
        raw_detail = exc.read().decode("utf-8", errors="replace")
        try:
            parsed_detail = json.loads(raw_detail)
            detail = parsed_detail.get("error", raw_detail) if isinstance(parsed_detail, dict) else raw_detail
        except json.JSONDecodeError:
            detail = raw_detail
        raise LocalAIError(f"Ollama returned HTTP {exc.code}: {detail or 'unknown error'}") from exc
    except URLError as exc:
        raise LocalAIError(
            f"Cannot reach local Ollama at {OLLAMA_BASE_URL}. Start Ollama and retry."
        ) from exc
    except TimeoutError as exc:
        raise LocalAIError("Ollama took too long to respond. Try again after the model finishes loading.") from exc

    if not isinstance(data, dict):
        raise LocalAIError("Ollama returned an unexpected response.")
    return data


def _openai_request(path: str, payload: dict) -> dict:
    if not OPENAI_API_KEY:
        raise LocalAIError("Set OPENAI_API_KEY to enable the hosted AI provider.")
    request = Request(
        f"{OPENAI_BASE_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=AI_TIMEOUT_SECONDS) as response:
            data = json.loads(response.read().decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise LocalAIError("The hosted AI provider returned invalid JSON.") from exc
    except HTTPError as exc:
        raw_detail = exc.read().decode("utf-8", errors="replace")
        try:
            parsed_detail = json.loads(raw_detail)
            error = parsed_detail.get("error", parsed_detail) if isinstance(parsed_detail, dict) else raw_detail
            detail = error.get("message", error) if isinstance(error, dict) else error
        except json.JSONDecodeError:
            detail = raw_detail
        raise LocalAIError(
            f"The hosted AI provider returned HTTP {exc.code}: {detail or 'unknown error'}"
        ) from exc
    except URLError as exc:
        raise LocalAIError("Cannot reach the configured hosted AI provider.") from exc
    except TimeoutError as exc:
        raise LocalAIError("The hosted AI provider took too long to respond.") from exc

    if not isinstance(data, dict):
        raise LocalAIError("The hosted AI provider returned an unexpected response.")
    return data


def get_ai_status() -> dict:
    if AI_PROVIDER == "openai_compatible":
        ai_message = ""
        if not OPENAI_API_KEY:
            ai_message = "Set OPENAI_API_KEY to enable the hosted AI provider."
        elif not OPENAI_CHAT_MODEL or not OPENAI_EMBEDDING_MODEL:
            ai_message = "Set both hosted chat and embedding model names."
        return {
            "ai_configured": not ai_message,
            "ai_provider": "OpenAI-compatible API",
            "ai_message": ai_message,
            "chat_model": OPENAI_CHAT_MODEL,
            "embedding_model": OPENAI_EMBEDDING_MODEL,
            "vector_backend": "postgresql+pgvector" if IS_POSTGRES else "sqlite+cosine",
        }

    ai_message = ""
    try:
        response = _ollama_request("/api/tags", timeout=2)
        models = response.get("models")
        if not isinstance(models, list):
            raise LocalAIError("Ollama returned an unexpected model list.")
        installed = {
            model.get("name")
            for model in models
            if isinstance(model, dict) and model.get("name")
        }
        missing = [
            model
            for model in (OLLAMA_CHAT_MODEL, OLLAMA_EMBEDDING_MODEL)
            if model not in installed and f"{model}:latest" not in installed
        ]
        if missing:
            pulls = " and ".join(f"`ollama pull {model}`" for model in missing)
            ai_message = f"Required local model(s) missing: {', '.join(missing)}. Run {pulls}."
    except LocalAIError as exc:
        ai_message = str(exc)

    return {
        "ai_configured": not ai_message,
        "ai_provider": "Ollama (local)",
        "ai_message": ai_message,
        "chat_model": OLLAMA_CHAT_MODEL,
        "embedding_model": OLLAMA_EMBEDDING_MODEL,
        "vector_backend": "postgresql+pgvector" if IS_POSTGRES else "sqlite+cosine",
    }


def create_embeddings(texts: list[str], batch_size: int = 100) -> list[list[float]]:
    if not texts:
        return []
    vectors: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        if AI_PROVIDER == "openai_compatible":
            response = _openai_request(
                "/embeddings",
                {
                    "model": OPENAI_EMBEDDING_MODEL,
                    "input": batch,
                    "dimensions": EMBEDDING_DIMENSIONS,
                },
            )
            embedding_items = response.get("data")
            if isinstance(embedding_items, list) and all(
                isinstance(item, dict) for item in embedding_items
            ):
                embeddings = [
                    item.get("embedding")
                    for item in sorted(embedding_items, key=lambda item: item.get("index", 0))
                ]
            else:
                embeddings = None
        else:
            response = _ollama_request(
                "/api/embed",
                {"model": OLLAMA_EMBEDDING_MODEL, "input": batch},
            )
            embeddings = response.get("embeddings")
        if not isinstance(embeddings, list) or len(embeddings) != len(batch):
            raise LocalAIError("The AI provider returned an unexpected number of embeddings.")
        if any(
            not isinstance(vector, list)
            or len(vector) != EMBEDDING_DIMENSIONS
            or any(not isinstance(value, (int, float)) for value in vector)
            for vector in embeddings
        ):
            raise LocalAIError(
                f"AI embeddings must contain {EMBEDDING_DIMENSIONS} values. Check the configured embedding model."
            )
        vectors.extend(embeddings)
    return vectors


def _generate_chat_content(messages: list[dict]) -> str:
    if AI_PROVIDER == "openai_compatible":
        response = _openai_request(
            "/chat/completions",
            {
                "model": OPENAI_CHAT_MODEL,
                "messages": messages,
                "temperature": 0.15,
                "response_format": {"type": "json_object"},
            },
        )
        choices = response.get("choices")
        choice = choices[0] if isinstance(choices, list) and choices else None
        message = choice.get("message") if isinstance(choice, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
    else:
        response = _ollama_request(
            "/api/chat",
            {
                "model": OLLAMA_CHAT_MODEL,
                "messages": messages,
                "stream": False,
                "format": "json",
                "options": {"temperature": 0.15, "num_ctx": 8192},
            },
        )
        message = response.get("message")
        content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise LocalAIError("The AI provider returned an empty chat response.")
    return content


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    a = np.asarray(vec_a, dtype=np.float32)
    b = np.asarray(vec_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


def _parse_json_response(raw_text: str, fallback: dict) -> dict:
    try:
        parsed = json.loads(raw_text)
        if isinstance(parsed, dict):
            return parsed
    except (json.JSONDecodeError, TypeError):
        pass
    return fallback


def _as_string_list(value, default: list[str] | None = None) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return default or []


def generate_answer(question: str, context_items: list[dict]) -> dict:
    if not context_items:
        return {
            "answer": (
                "I could not find relevant passages in your uploaded documents to answer this question. "
                "Please upload a relevant PDF, DOCX, or TXT document, or rephrase your query."
            ),
            "evidence_status": "insufficient",
            "key_insights": [],
            "actions": [
                "Upload the relevant policy, report, or manual to your document library.",
                "Try rephrasing the question using terms present in your files.",
            ],
            "missing_info": "No matching document excerpts were retrieved from the current knowledge base.",
        }

    formatted_context = "\n\n".join(
        f"[Excerpt {idx + 1} | Source: {item['filename']} | "
        f"Page: {item.get('page_number') or 'N/A'} | "
        f"Relevance: {item.get('relevance', 0):.1f}%]\n{item['content']}"
        for idx, item in enumerate(context_items)
    )

    raw = _generate_chat_content(
        [
            {"role": "system", "content": RAG_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"User Question: {question}\n\nRetrieved Document Excerpts:\n{formatted_context}",
            },
        ]
    )
    fallback = {
        "answer": raw.strip() or "No answer was generated.",
        "evidence_status": "partial",
        "key_insights": [],
        "actions": ["Verify the cited document excerpts directly before taking action."],
        "missing_info": "Structured extraction was unavailable; review the cited excerpts directly.",
    }
    data = _parse_json_response(raw, fallback)

    status = str(data.get("evidence_status", "partial")).lower()
    if status not in ("sufficient", "partial", "insufficient"):
        status = "partial"

    return {
        "answer": str(data.get("answer") or fallback["answer"]).strip(),
        "evidence_status": status,
        "key_insights": _as_string_list(data.get("key_insights")),
        "actions": _as_string_list(
            data.get("actions"),
            ["Review the cited document excerpts and confirm details with the relevant authority."],
        ),
        "missing_info": str(
            data.get("missing_info")
            or "Verify edge cases, effective dates, and authority-specific requirements in the original file."
        ).strip(),
    }


def _format_doc_for_compare(doc: dict, max_chars: int = 16000) -> str:
    text = doc.get("text", "")
    extra_chunks = doc.get("relevant_excerpts") or []
    parts = [text[:max_chars]]
    if len(text) > max_chars and extra_chunks:
        parts.append(
            "\n--- Additional Retrieved Excerpts Relevant to Question ---\n"
            + "\n\n".join(extra_chunks)
        )
    elif len(text) > max_chars:
        parts.append("\n[Note: Document text truncated at 16,000 characters for length.]")
    return "\n".join(parts)


def generate_comparison(question: str, doc_a: dict, doc_b: dict) -> dict:
    prompt = (
        f"Comparison Request: {question}\n\n"
        f"=== DOCUMENT A: {doc_a['filename']} ===\n{_format_doc_for_compare(doc_a)}\n\n"
        f"=== DOCUMENT B: {doc_b['filename']} ===\n{_format_doc_for_compare(doc_b)}"
    )

    raw = _generate_chat_content(
        [
            {"role": "system", "content": COMPARE_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ]
    )
    fallback = {
        "summary": raw.strip() or "No comparison was generated.",
        "similarities": [],
        "differences": [],
        "missing_details": [],
        "recommendations": ["Review both original documents side-by-side before making a decision."],
    }
    data = _parse_json_response(raw, fallback)

    similarities = [
        {
            "topic": str(item.get("topic", "Shared point")),
            "detail": str(item.get("detail", "")),
        }
        for item in (data.get("similarities") or [])
        if isinstance(item, dict) and item.get("detail")
    ]
    differences = [
        {
            "topic": str(item.get("topic", "Difference")),
            "doc_a_detail": str(item.get("doc_a_detail", "Not specified")),
            "doc_b_detail": str(item.get("doc_b_detail", "Not specified")),
            "implication": str(item.get("implication", "")),
        }
        for item in (data.get("differences") or [])
        if isinstance(item, dict)
    ]

    return {
        "summary": str(data.get("summary") or fallback["summary"]).strip(),
        "similarities": similarities,
        "differences": differences,
        "missing_details": _as_string_list(data.get("missing_details")),
        "recommendations": _as_string_list(
            data.get("recommendations"),
            ["Verify critical differences directly in both source files."],
        ),
    }
