"""One OpenAI-compatible chat client.

xAI Grok, Groq, OpenAI, and most other gateways share /chat/completions.
Set LLM_API_KEY, LLM_BASE_URL, and LLM_MODEL. An empty key never calls out.
"""

from __future__ import annotations

import json
import logging

import httpx

from app.config import get_settings

logger = logging.getLogger("equip")


def configured() -> bool:
    return bool(get_settings().llm_api_key)


def status(ping: bool, db=None) -> dict:
    """What the running process will call. The key itself is never returned."""
    from app.prompts import CATALOG_SYSTEM, MATCH_SYSTEM, PING_SYSTEM, PING_USER, PREPARE_SYSTEM

    settings = get_settings()
    result = {
        "configured": bool(settings.llm_api_key),
        "base_url": settings.llm_base_url,
        "model": settings.llm_model,
        "called": False,
        "ok": False,
        "detail": "Set LLM_API_KEY in backend/.env and start the API again. The file is read at startup.",
        "prompts": {
            "unknown_instrument": CATALOG_SYSTEM,
            "prepare_instrument": PREPARE_SYSTEM,
            "spare_match": MATCH_SYSTEM,
        },
    }
    if not ping:
        return result
    if not result["configured"]:
        result["detail"] = "LLM_API_KEY is empty. Name matching still works. Start the API again after the key is saved."
        return result
    try:
        data = complete_json(PING_SYSTEM, PING_USER)
        if db is not None:
            from app.llm_log import record_llm_call

            record_llm_call(db, purpose="ping", key="ping", reused=False)
    except Exception:
        logger.exception("model check failed")
        if db is not None:
            from app.llm_log import record_llm_call

            record_llm_call(db, purpose="ping", key="ping", reused=False)
        result["called"] = True
        result["detail"] = "The model did not answer. Check the key, LLM_BASE_URL, and LLM_MODEL, then start the API again."
        return result
    result["called"] = True
    result["ok"] = data.get("ok") is True
    result["detail"] = "The model answered." if result["ok"] else "The model answered in an unexpected shape."
    return result


def complete_json(system: str, user: str) -> dict:
    settings = get_settings()
    if not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY is empty.")
    url = f"{settings.llm_base_url}/chat/completions"
    payload = {
        "model": settings.llm_model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    try:
        response = httpx.post(
            url,
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            json=payload,
            timeout=30,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
    except Exception:
        logger.exception("model call failed")
        raise
    return _json_object(content)


def _json_object(content: str) -> dict:
    text = (content or "").strip()
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("The model did not return JSON.")
    data = json.loads(text[start : end + 1])
    if not isinstance(data, dict):
        raise ValueError("The model did not return an object.")
    return data
