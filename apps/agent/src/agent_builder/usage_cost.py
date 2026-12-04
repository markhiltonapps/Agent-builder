"""What a call cost the voice provider, worked out from the token counts the model reports.

Every figure here is an ESTIMATE from published list prices, kept in one place so it is easy to
correct. The tokens themselves are exact (the provider counts them); only the dollar amounts depend
on the rates below. A model with no known rate is listed with its tokens and left out of the total
(see ``unpriced``), so the total never hides a cost it could not work out.
"""

from __future__ import annotations

from typing import Any

# Gemini Live, US dollars per 1,000,000 tokens (audio is 25 tokens per second of sound).
GEMINI_PER_MILLION = {
    "audio_in": 3.00,
    "audio_out": 12.00,
    "text_in": 0.75,
    "text_out": 4.50,  # includes the model's hidden "thinking"
}

# OpenAI GPT-Live: a flat price per minute of voice session. The reasoning model behind it
# (and any tools) is billed separately by OpenAI and shows up under ``unpriced``.
OPENAI_VOICE_PER_MINUTE = 0.05


def _family(entry: dict[str, Any]) -> str:
    name = f"{entry.get('provider', '')} {entry.get('model', '')}".lower()
    if "gemini" in name or "google" in name:
        return "gemini"
    if "gpt-live" in name:
        return "openai_voice"
    return "other"


def _gemini(entry: dict[str, Any]) -> dict[str, Any]:
    audio_in = int(entry.get("input_audio_tokens") or 0)
    text_in = int(entry.get("input_text_tokens") or 0)
    if not (audio_in or text_in):  # a provider that reports only a total
        text_in = int(entry.get("input_tokens") or 0)
    audio_out = int(entry.get("output_audio_tokens") or 0)
    text_out = int(entry.get("output_text_tokens") or 0)
    text_out += int(entry.get("output_reasoning_tokens") or 0)
    tokens = {
        "audio_in": audio_in,
        "audio_out": audio_out,
        "text_in": text_in,
        "text_out": text_out,
    }
    cost = sum(tokens[k] * GEMINI_PER_MILLION[k] / 1_000_000 for k in tokens)
    return {"tokens": tokens, "estimated_cost_usd": round(cost, 5)}


def summarize_usage(model_usage: list[Any], *, duration_s: float) -> dict[str, Any]:
    """Tokens per model plus an estimated total and per-minute cost for the call.

    ``model_usage`` is what LiveKit's ``session.usage.model_usage`` returns, collected over every
    session of the call (a call that fails over to a backup voice has more than one).
    """
    entries: list[dict[str, Any]] = []
    unpriced: list[str] = []
    total = 0.0
    for item in model_usage:
        raw = item.model_dump() if hasattr(item, "model_dump") else dict(item)
        if raw.get("type") not in (None, "llm_usage"):
            continue  # speech-to-text, turn detection and the like cost nothing here
        who = f"{raw.get('provider') or '?'}/{raw.get('model') or '?'}"
        family = _family(raw)
        entry: dict[str, Any] = {"model": who, "family": family}
        if family == "gemini":
            entry.update(_gemini(raw))
            total += entry["estimated_cost_usd"]
        elif family == "openai_voice":
            seconds = float(raw.get("session_duration") or 0) or float(duration_s)
            cost = round(seconds / 60 * OPENAI_VOICE_PER_MINUTE, 5)
            entry.update({"voice_seconds": round(seconds, 1), "estimated_cost_usd": cost})
            total += cost
        else:
            entry["tokens"] = {
                "input": int(raw.get("input_tokens") or 0),
                "output": int(raw.get("output_tokens") or 0),
            }
            entry["estimated_cost_usd"] = None
            unpriced.append(who)
        entries.append(entry)

    minutes = max(float(duration_s), 0.0) / 60
    return {
        "entries": entries,
        "estimated_cost_usd": round(total, 5),
        "per_minute_usd": round(total / minutes, 5) if minutes > 0 else None,
        "duration_s": round(float(duration_s), 1),
        "unpriced": unpriced,
        "note": "Estimate from list prices. Models in 'unpriced' (such as OpenAI's reasoning "
        "model) are billed on top and are not in the total.",
    }


def one_line(usage: dict[str, Any]) -> str:
    """A short log line for the voice-worker log."""
    per_min = usage.get("per_minute_usd")
    per_min_text = f"${per_min:.4f}/min" if per_min is not None else "n/a"
    extra = f" (+ unpriced: {', '.join(usage['unpriced'])})" if usage.get("unpriced") else ""
    return (
        f"call cost estimate: ${usage['estimated_cost_usd']:.4f} over "
        f"{usage['duration_s']:.0f}s = {per_min_text}{extra}"
    )
