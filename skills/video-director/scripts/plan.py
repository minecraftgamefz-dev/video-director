"""Shot planning: turn a one-line prompt into a validated shot list.

A text model writes the plan as JSON; this module owns the prompt, the
parsing (models love wrapping JSON in prose/fences), and the validation
that keeps the rest of the pipeline honest about what it can render.
"""

import json
import re

SHOT_TYPES = ("title", "image", "diagram", "clip")
DIAGRAM_KINDS = ("bars", "steps", "orbit")

PLAN_SYSTEM = """You are a video director planning a short narrated video.
Reply with ONLY a JSON object, no prose, no code fences, in exactly this shape:
{
  "title": "short video title, at most 6 words",
  "shots": [
    {
      "narration": "one spoken sentence, 14 to 24 words",
      "image_prompt": "detailed still-image prompt, cinematic, no text or words in the image",
      "shot_type": "title" | "image" | "diagram" | "clip",
      "motion": "zoom_in" | "zoom_out" | "pan_left" | "pan_right",
      "diagram": null or {"kind": "bars"|"steps"|"orbit", "title": "...",
                          "items": [{"label": "...", "value": 0}]}
    }
  ]
}
Rules:
- Exactly {n_shots} shots. Shot 1 is shot_type "title". Exactly one shot is
  "diagram" (not the first or last) and it explains the key idea with real
  numbers or steps from the topic. {clip_rule}
- All other shots are "image".
- Narration must flow as one script when read in order, warm and concrete,
  no "in this video" filler. Total spoken time should be 35-55 seconds.
- Facts and numbers must be correct - explain the real mechanism and
  double-check every figure (for example Moon phases: new 0%, first
  quarter 50%, full 100%, last quarter 50% illuminated; the cycle is
  about 29.5 days). Diagram values must be real values, never invented.
- image_prompt describes a 16:9 scene that matches the narration line.
  Never ask for text, captions, logos or watermarks in the image.
- For "bars" diagrams give 3-5 items with numeric values that share
  ONE unit and scale (never mix hours with degrees), labels at most
  3 words each. For "steps"
  give 3-5 items with value 0. For "orbit" give 4 items naming the
  positions/phases in order starting with the one closest to the sun
  (for Moon phases: new, first quarter, full, last quarter), value 0.
"""


def plan_messages(prompt, n_shots=6, try_clip=False):
    clip_rule = (
        'Exactly one shot is "clip": the most motion-worthy moment, described '
        "in image_prompt as a moving scene."
        if try_clip
        else 'No shot is "clip".'
    )
    system = (PLAN_SYSTEM.replace("{n_shots}", str(n_shots))
              .replace("{clip_rule}", clip_rule))
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": "Video prompt: %s" % prompt},
    ]


def extract_json(text):
    """Pull the first JSON object out of a model reply."""
    if not text:
        raise ValueError("empty plan reply")
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    candidate = fenced.group(1) if fenced else None
    if candidate is None:
        start = text.find("{")
        end = text.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("no JSON object in plan reply: %r" % text[:200])
        candidate = text[start:end + 1]
    return json.loads(candidate)


def validate_plan(raw, n_shots=6, try_clip=False):
    """Validate + normalise a parsed plan. Raises ValueError with detail."""
    if not isinstance(raw, dict) or not isinstance(raw.get("shots"), list):
        raise ValueError("plan has no shots list")
    shots = raw["shots"]
    if len(shots) != n_shots:
        raise ValueError("expected %d shots, got %d" % (n_shots, len(shots)))
    clean = []
    counts = {t: 0 for t in SHOT_TYPES}
    for i, shot in enumerate(shots):
        if not isinstance(shot, dict):
            raise ValueError("shot %d is not an object" % (i + 1))
        narration = str(shot.get("narration") or "").strip()
        image_prompt = str(shot.get("image_prompt") or "").strip()
        shot_type = str(shot.get("shot_type") or "image").strip().lower()
        motion = str(shot.get("motion") or "zoom_in").strip().lower()
        if len(narration.split()) < 6:
            raise ValueError("shot %d narration too short: %r" % (i + 1, narration))
        if not image_prompt:
            raise ValueError("shot %d has no image_prompt" % (i + 1))
        if shot_type not in SHOT_TYPES:
            raise ValueError("shot %d bad shot_type %r" % (i + 1, shot_type))
        if motion not in ("zoom_in", "zoom_out", "pan_left", "pan_right"):
            motion = "zoom_in"
        diagram = shot.get("diagram")
        if shot_type == "diagram":
            diagram = _validate_diagram(diagram, i)
        else:
            diagram = None
        counts[shot_type] += 1
        clean.append({
            "index": i + 1,
            "narration": narration,
            "image_prompt": image_prompt,
            "shot_type": shot_type,
            "motion": motion,
            "diagram": diagram,
        })
    if clean[0]["shot_type"] != "title":
        clean[0]["shot_type"] = "title"
        counts["title"] = 1
    if counts["diagram"] != 1:
        raise ValueError("expected exactly 1 diagram shot, got %d" % counts["diagram"])
    if try_clip and counts["clip"] != 1:
        raise ValueError("expected exactly 1 clip shot, got %d" % counts["clip"])
    if not try_clip and counts["clip"]:
        raise ValueError("clip shot present but clips not enabled")
    title = str(raw.get("title") or "Untitled video").strip()
    return {"title": title, "shots": clean}


def _validate_diagram(diagram, i):
    if not isinstance(diagram, dict):
        raise ValueError("shot %d diagram shot has no diagram spec" % (i + 1))
    kind = str(diagram.get("kind") or "").strip().lower()
    if kind not in DIAGRAM_KINDS:
        raise ValueError("shot %d bad diagram kind %r" % (i + 1, kind))
    items = diagram.get("items") or []
    clean_items = []
    for item in items[:5]:
        if not isinstance(item, dict):
            continue
        label = str(item.get("label") or "").strip()
        if not label:
            continue
        try:
            value = float(item.get("value") or 0)
        except (TypeError, ValueError):
            value = 0.0
        clean_items.append({"label": label[:40], "value": value})
    if len(clean_items) < 3:
        raise ValueError("shot %d diagram needs >=3 items" % (i + 1))
    if kind == "bars" and all(it["value"] <= 0 for it in clean_items):
        raise ValueError("shot %d bars diagram has no positive values" % (i + 1))
    return {
        "kind": kind,
        "title": str(diagram.get("title") or "Diagram").strip()[:60],
        "items": clean_items,
    }


def resolve_clip_shot(shot, clip_error):
    """Decide what a clip shot becomes after the optional-clips attempt.

    clip_error is None when a real clip was generated, otherwise the
    refusal text. On refusal the shot falls back to a code-rendered
    animated shot (same image, stronger motion) and the refusal is kept
    on the shot for the run log. The fallback never pretends to be a
    model-generated clip.
    """
    resolved = dict(shot)
    if clip_error is None:
        resolved["render_as"] = "clip"
        resolved["clip_refusal"] = None
    else:
        resolved["render_as"] = "animated_fallback"
        resolved["clip_refusal"] = str(clip_error)
    return resolved
