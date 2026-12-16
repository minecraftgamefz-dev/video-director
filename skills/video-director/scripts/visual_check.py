"""Visual check: look at your own output before delivering it.

Two layers, both recorded in the run log:
1. Deterministic local checks - caption pixel width vs the frame
   (title-safe area), black-frame detection from frame brightness.
2. A vision model critique of extracted frames with a strict
   checklist (caption overflow, contrast, framing, mismatch with the
   narration, black frames), returned as JSON issues.

Fixable issue kinds map to a caption-style upgrade + re-render. The
check is deliberately critical: captions must sit inside a 5% safe
margin on both sides and be readable against the picture.
"""

import base64
import json
import os
import re
import subprocess

from compositor import wrap_caption, find_font

SAFE_MARGIN_PX = 64          # 5% of 1280
FRAME_W = 1280
FIXABLE_KINDS = {"caption_overflow", "caption_contrast",
                 "caption_safe_area", "caption_truncated"}

VISION_SYSTEM = """You are a strict video QA reviewer. You are shown frames
from a short narrated video, one per shot, in order, with the narration
line for each. Find real problems only. Check every frame for:
- caption_overflow: caption text cut off at the left/right edge, or
  running past the frame edge
- caption_contrast: caption hard to read against the picture (no backing
  box over a busy/bright background)
- caption_truncated: caption missing entirely, or missing words from
  the narration line (compare the caption text with the narration)
- framing: main subject cut off, awkward crop, mostly empty frame,
  title text running off the left/right edge, diagram labels
  overlapping each other
- black_frame: frame (nearly) black or blank
- mismatch: picture clearly does not match the narration line
Reply with ONLY JSON:
{"issues": [{"shot": 1, "kind": "caption_overflow", "detail": "..."}],
 "verdict": "pass" or "fix"}
If there are no problems, issues is empty and verdict is "pass".
Be critical about captions: text touching or crossing the frame edge is
always an issue."""


def extract_frames(video_path, shot_starts, out_dir, width=960):
    """One frame near the middle of each shot. Returns list of paths."""
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for i, (start, dur) in enumerate(shot_starts):
        at = start + min(dur / 2.0, dur - 0.6)
        path = os.path.join(out_dir, "frame_%d.jpg" % (i + 1))
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % at,
             "-i", video_path, "-frames:v", "1",
             "-vf", "scale=%d:-2" % width, "-q:v", "4", path],
            check=True)
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            raise RuntimeError(
                "frame extraction produced no file for shot %d at %.2fs "
                "(video stream may be shorter than the container)"
                % (i + 1, at))
        paths.append(path)
    return paths


def shot_start_times(shots, xfade=0.5):
    starts, t = [], 0.0
    for shot in shots:
        starts.append((t, shot["duration"]))
        t += shot["duration"] - xfade
    return starts


def caption_pixel_width(text, style, font_path=None):
    from PIL import ImageFont
    font = ImageFont.truetype(font_path or find_font(),
                              style["caption_fontsize"])
    wrapped = wrap_caption(text, style)
    return max(font.getlength(line) for line in wrapped.split("\n"))


def local_checks(shots, style, frame_paths):
    """Deterministic issues: caption fit + black frames."""
    from PIL import Image
    issues = []
    usable = FRAME_W - 2 * SAFE_MARGIN_PX
    for shot in shots:
        wrapped = wrap_caption(shot["narration"], style)
        if wrapped.split() != shot["narration"].split():
            issues.append({
                "shot": shot["index"], "kind": "caption_truncated",
                "source": "local",
                "detail": "wrapped caption drops words: %r" % wrapped,
            })
        width = caption_pixel_width(shot["narration"], style)
        if width > FRAME_W:
            issues.append({
                "shot": shot["index"], "kind": "caption_overflow",
                "source": "local",
                "detail": "caption measures %.0fpx wide in a %dpx frame "
                          "(single line, %dpt) - text runs off both edges"
                          % (width, FRAME_W, style["caption_fontsize"]),
            })
        elif width > usable:
            issues.append({
                "shot": shot["index"], "kind": "caption_safe_area",
                "source": "local",
                "detail": "caption measures %.0fpx, wider than the %dpx "
                          "title-safe area" % (width, usable),
            })
    for i, path in enumerate(frame_paths):
        img = Image.open(path).convert("L").resize((64, 36))
        pixels = list(img.getdata())
        mean = sum(pixels) / len(pixels)
        if mean < 8:
            issues.append({
                "shot": i + 1, "kind": "black_frame", "source": "local",
                "detail": "frame mean brightness %.1f/255 - effectively black"
                          % mean,
            })
    return issues


def vision_messages(shots, frame_paths):
    lines = ["Narration per shot:"]
    for shot in shots:
        lines.append("Shot %d: %s" % (shot["index"], shot["narration"]))
    content = [{"type": "text", "text": "\n".join(lines)}]
    for path in frame_paths:
        with open(path, "rb") as fh:
            b64 = base64.b64encode(fh.read()).decode("ascii")
        content.append({
            "type": "image_url",
            "image_url": {"url": "data:image/jpeg;base64," + b64},
        })
    return [
        {"role": "system", "content": VISION_SYSTEM},
        {"role": "user", "content": content},
    ]


def parse_vision_reply(text):
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text or "", re.S)
    candidate = fenced.group(1) if fenced else None
    if candidate is None:
        start, end = (text or "").find("{"), (text or "").rfind("}")
        if start < 0 or end <= start:
            return {"issues": [], "verdict": "unparsed", "raw": text}
        candidate = text[start:end + 1]
    try:
        data = json.loads(candidate)
    except ValueError:
        return {"issues": [], "verdict": "unparsed", "raw": text}
    issues = []
    for issue in data.get("issues") or []:
        if isinstance(issue, dict) and issue.get("kind"):
            issues.append({
                "shot": issue.get("shot"),
                "kind": str(issue["kind"]),
                "detail": str(issue.get("detail") or ""),
                "source": "vision",
            })
    return {"issues": issues, "verdict": data.get("verdict") or "fix"}


def decide_fix(issues):
    """Return (needs_rerender, reason). Only caption issues are auto-fixed
    by the style upgrade; anything else is reported, not hidden."""
    fixable = [i for i in issues if i["kind"] in FIXABLE_KINDS]
    if fixable:
        kinds = sorted({i["kind"] for i in fixable})
        return True, "caption problems found (%s) - applying wrapped, " \
                     "boxed, safe-area caption style and re-rendering" \
                     % ", ".join(kinds)
    return False, "no auto-fixable caption problems"
