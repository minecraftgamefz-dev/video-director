# Examples

Two finished videos made end to end by the video-director pipeline
(`skills/video-director/`), on quest credit only - no paid balance.
Each folder is a complete run: prompt, shot plan, generated assets,
the generated render code (draft + fixed), extracted check frames,
draft and final MP4s, the full run log, and the per-call cost ledger.

## 01-moon-phases - "Why the Moon Changes Shape"

- Prompt: "Why the Moon changes shape: a gentle 45-second explainer
  for curious kids and adults"
- `video.mp4`: 39.8s, 1280x720, 3.7 MB, 6 shots, voice narration,
  captions, Manim bar-chart explainer shot.
- Includes the optional clips path: shot 6 asked
  `alibaba/wan-2.2-fast` for a generated clip, the platform refused
  (video models are paid-only; see the verbatim 402 in `run_log.md`),
  and the shot fell back to a code-rendered animated clip.
- Visual check found single-line captions overflowing the frame on
  every shot (local pixel measurements + vision critique), the
  pipeline re-rendered with wrapped, boxed, safe-area captions, and
  re-checked. Later review passes also caught and fixed a caption
  eaten by drawtext `%` expansion and caption/diagram-label overlap;
  every pass is in the log.
- Total cost: **0.027912 Pollen** (`costs.md`), including the extra
  vision-check passes from those review iterations. A single clean
  run of this video costs about 0.023 Pollen.

## 02-sourdough - "How Sourdough Rises: Wild Yeast, Patience, and a Very Hot Oven"

- Prompt: "How a sourdough loaf rises: wild yeast, patience, and a
  very hot oven, explained in about 45 seconds"
- `video.mp4`: 47.7s, 1280x720, 6.7 MB, 6 shots, voice narration
  (onyx), captions, Manim bar-chart explainer shot.
- Visual check caught the same caption overflow in the draft, plus
  (on review) a title running off both edges and overlapping diagram
  labels; all fixed and re-checked, logged in `run_log.md`.
- Total cost: **0.028486 Pollen** (`costs.md`), including review
  iteration vision passes. First clean run was 0.025047 Pollen -
  which matched the account balance delta for that run exactly.

Costs are computed per call from published model pricing and the
usage the API reports (see `skills/video-director/scripts/ledger.py`).
Refused requests are recorded at 0 - they are not charged.
