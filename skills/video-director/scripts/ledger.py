"""Cost ledger for one director run.

Every Pollinations call the pipeline makes is recorded with the model,
what was asked for, the usage the API reported (when it reports any),
and the cost in Pollen computed from the published per-model pricing
(verified against GET https://gen.pollinations.ai/models on 2026-12-15).

Pricing notes (all quest-credit eligible unless noted):
- black-forest-labs/flux.1-schnell: 0.002 Pollen per image (flat).
- tongyi-mai/z-image-turbo:         0.004 Pollen per image (flat).
- openai/tts-1:                     0.000015 Pollen per input character
                                    (speech is billed by character count).
- microsoft/mai-voice-2.1-flash:    0.00001125 Pollen per input character.
- openai/gpt-5.4-nano (text/vision): 0.00000015 per prompt token,
                                    0.0000009375 per completion token.
- alibaba/wan-2.2-fast (video):     0.01 Pollen per second, paid_only.
                                    Recorded at 0 when the platform refuses
                                    the call on a quest-credit balance;
                                    refused requests are not charged.
"""

import json
import time

PRICING = {
    "black-forest-labs/flux.1-schnell": {"per_image": 0.002},
    "tongyi-mai/z-image-turbo": {"per_image": 0.004},
    "openai/tts-1": {"per_char": 0.000015},
    "microsoft/mai-voice-2.1-flash": {"per_char": 0.00001125},
    "openai/gpt-5.4-nano": {
        "prompt_token": 0.00000015,
        "cached_token": 0.000000015,
        "completion_token": 0.0000009375,
    },
    "alibaba/wan-2.2-fast": {"per_video_second": 0.01},
}


def text_cost(model, usage):
    """Cost of a chat completion from its reported usage dict."""
    rates = PRICING[model]
    usage = usage or {}
    prompt = usage.get("prompt_tokens") or 0
    completion = usage.get("completion_tokens") or 0
    details = usage.get("prompt_tokens_details") or {}
    cached = details.get("cached_tokens") or 0
    fresh = max(prompt - cached, 0)
    return (
        fresh * rates["prompt_token"]
        + cached * rates.get("cached_token", rates["prompt_token"])
        + completion * rates["completion_token"]
    )


class Ledger:
    def __init__(self):
        self.entries = []

    def add(self, kind, model, detail, cost_pollen, usage=None, note=None):
        entry = {
            "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "kind": kind,
            "model": model,
            "detail": detail,
            "cost_pollen": round(float(cost_pollen), 8),
        }
        if usage is not None:
            entry["usage"] = usage
        if note:
            entry["note"] = note
        self.entries.append(entry)
        return entry

    def total(self):
        return round(sum(e["cost_pollen"] for e in self.entries), 8)

    def by_kind(self):
        totals = {}
        for e in self.entries:
            totals[e["kind"]] = round(totals.get(e["kind"], 0.0) + e["cost_pollen"], 8)
        return totals

    def to_dict(self):
        return {
            "entries": self.entries,
            "total_pollen": self.total(),
            "by_kind": self.by_kind(),
        }

    def to_json(self):
        return json.dumps(self.to_dict(), indent=2)

    def markdown_table(self):
        lines = [
            "| # | Kind | Model | Detail | Cost (Pollen) |",
            "|---|------|-------|--------|---------------|",
        ]
        for i, e in enumerate(self.entries, 1):
            detail = str(e["detail"]).replace("|", "/")
            if len(detail) > 70:
                detail = detail[:67] + "..."
            lines.append(
                "| %d | %s | %s | %s | %.6f |"
                % (i, e["kind"], e["model"], detail, e["cost_pollen"])
            )
        lines.append("| | **Total** | | | **%.6f** |" % self.total())
        return "\n".join(lines)
