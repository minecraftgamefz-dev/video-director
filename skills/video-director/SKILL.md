---
name: video-director
description: Turn a one-line prompt into a finished narrated MP4 by writing code - plan shots with a text model, generate image and voice assets, render each shot with generated ffmpeg/Manim code, assemble with transitions, then extract frames and have a vision model critique them before delivery. Runs on quest credit by default; model-generated clips are an optional paid extra with a code-rendered fallback.
---

# Video Director

You are the director, not a prompt-and-pray video generator. You plan
the shots, generate the assets, **write the code that renders every
shot**, assemble the edit, look at your own output, fix what is wrong,
and only then deliver. The generated render code ships with every run,
so the whole video is reproducible from its assets.

## The pipeline

Run it end to end:

```bash
python3 scripts/director.py "Why the Moon changes shape" \
    --out examples/moon-phases --try-clip \
    --manim-python .venv-manim/bin/python
```

That one command does all six stages below and writes `video.mp4`,
`plan.json`, `generated/render_*.py`, `run_log.md`, and `costs.md`
into the output folder. The stages, and the rules that keep them
honest:

### 1. Plan shots (text model -> JSON)

A cheap text model (`openai/gpt-5.4-nano`) returns a shot list as
JSON: narration line, image prompt, shot type (`title`, `image`,
`diagram`, `clip`), camera motion, and a diagram spec for the
explainer shot. Validate before trusting it (`scripts/plan.py`):
exactly the requested shot count, one diagram shot with real numbers
or steps, narration long enough to speak, no clip shot unless clips
were requested. If validation fails, send the error back and let the
model fix its own plan once. Narration drives timing later, so write
lines of 14-24 words that flow as one script.

### 2. Generate assets (quest credit)

- **Images**: `black-forest-labs/flux.1-schnell` (0.002 Pollen each,
  quest-credit eligible) at 1280x720, one per shot, seeded.
  `tongyi-mai/z-image-turbo` (0.004) is the step-up option.
- **Narration**: `openai/tts-1` (0.000015 Pollen per character),
  one MP3 per shot. Shot duration = measured narration length + 0.9s
  of breathing room. Never guess durations; probe them with ffprobe.
- Downloads from `gen.pollinations.ai` can truncate mid-body on some
  networks. Resume with `Range` requests and retry transient
  connection failures (see `scripts/pollinations_client.py`). Do not
  blindly retry POSTs - that can double-charge.
- Sign-in is Pollinations Pay: on first run the client prints a
  device-flow link and the user approves a scoped key in their
  browser; it is cached in `~/.pollinations/credentials.json`
  (`POLLINATIONS_API_KEY` overrides for automation). Never print
  the key, never put it in a log, a generated file, or a URL.

### 3. Code-render each shot

The director writes a self-contained Python render script per pass
(`generated/render_draft.py`, `generated/render_final.py`) containing
the shot list, caption style, and ffmpeg filter graphs, then executes
it. Shot types:

- **title / image**: still image with a Ken Burns move (ffmpeg
  `zoompan` for zoom in/out, animated `crop` for pans), burned-in
  caption via `drawtext` with a text file (avoids escaping bugs),
  fade in/out.
- **diagram**: the explainer shot, rendered by code. If Manim is
  installed, the director generates a Manim scene
  (`generated/diagram_scene.py` - bars, steps, or orbit) and renders
  it at 720p. Without Manim, the render script draws the same spec as
  PIL animation frames. Either way it is code, not a stock clip.
- **clip**: see the optional paid path below.
- **Assembly**: `xfade` video transitions (0.5s) + `acrossfade`
  audio. Narration is delayed 0.35s and padded so transitions eat
  silence, not words.

### 4. Optional generated clips (paid extra)

Shot type `clip` asks the cheapest video model
(`alibaba/wan-2.2-fast`, 0.01 Pollen/second) for a real generated
clip. Be honest about the billing boundary: **every video model on
Pollinations is currently `paid_only`** - images, voice, text, and
vision run on quest credit, video does not. So:

- On a quest-credit-only balance the platform refuses the clip
  request. Log the refusal verbatim, record 0 cost (refused requests
  are not charged), and fall back to a code-rendered animated clip
  (stronger diagonal push-in on the shot's image). Never label the
  fallback as a model-generated clip, and never retry-spam the paid
  endpoint - one attempt per run.
- For a caller with paid credit the identical code path returns a
  real MP4 clip and it is scaled/cropped/trimmed into the shot like
  any other footage. Nothing else changes.

### 5. Visual check - look at your own output

Extract one frame per shot from the assembled draft and critique it
two ways (`scripts/visual_check.py`):

1. **Local, deterministic**: caption pixel width vs the frame and the
   5% title-safe area; black-frame detection from frame brightness.
2. **Vision model** (`openai/gpt-5.4-nano`, quest credit) with a
   strict checklist - caption overflow, caption contrast, framing,
   black frames, picture/narration mismatch - returning JSON issues.

The first render uses a naive caption style (single line, no backing
box) because that is what a first pass usually does, and long
narration lines overflow the frame. That is exactly what this gate
exists to catch: when caption problems are found, apply the fixed
style (wrapped to two lines, smaller, translucent backing box, inside
the safe area), re-render, and check the final render again. Log the
critique, the decision, and the re-check. If the vision model finds
something you cannot auto-fix (a mismatch, bad framing), report it in
the log - do not hide it, and do not invent problems that are not
there.

### 6. Deliver with receipts

Every run folder contains: the prompt, the shot plan, all assets, the
generated render code (draft and final), extracted check frames, the
draft and final MP4s, a timestamped run log, and a cost ledger
(`costs.json` / `costs.md`) with the exact per-call cost computed
from published model pricing and reported usage. A finished 6-shot,
~45 second video costs roughly 0.03-0.06 Pollen of quest credit.

## Rules

- **Never spend paid balance by default.** The default models above
  are all quest-credit eligible. The clip attempt is the one
  deliberate exception, and it is expected to be refused without paid
  credit. If any other call hits a paid/balance wall, stop and
  report it instead of working around it.
- **Never fabricate.** Every video, log line, and cost must come from
  a call or render that actually ran. A refused clip is logged as
  refused; a fallback is labelled a fallback.
- **Check before delivering.** No video ships without the frame
  critique in its log, including the fix and the re-check when the
  first render had problems.
- Keep each MP4 under 25 MB (720p, CRF 20 lands around 5-12 MB for
  45s) so it can live in a repo as evidence.

## Files

- `scripts/director.py` - CLI orchestrator for the whole pipeline.
- `scripts/plan.py` - plan prompt, JSON extraction, validation,
  clip-fallback decision.
- `scripts/pollinations_client.py` - API client with chunked,
  length-checked, Range-resume downloads.
- `scripts/compositor.py` - generates the per-run render script
  (ffmpeg filter graphs, PIL diagram animation, caption styles).
- `scripts/manim_diagram.py` - generates the Manim diagram scene.
- `scripts/visual_check.py` - frame extraction, local checks, vision
  critique, fix decision.
- `scripts/ledger.py` - per-call cost ledger from published pricing.
- `scripts/tests/test_pipeline.py` - offline tests
  (`python3 -m unittest discover -s scripts/tests`).

Requirements: Python 3.10+, ffmpeg/ffprobe, Pillow, requests
(preferred transport - stdlib urllib truncates media downloads on
some proxied networks; the client falls back to it with Range-resume
when requests is absent). Manim is optional
(`pip install manim` in a venv) and only upgrades the diagram shot.
