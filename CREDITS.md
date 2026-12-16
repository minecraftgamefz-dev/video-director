# Credits

Video Director bundles other people's skills and builds on other
people's ideas. Everything vendored here is copied unchanged from
upstream, licence files included; nothing upstream was edited. The
only changes are which files were copied (noted per skill below) and
where they sit in this repo.

## Vendored skills (unchanged)

### ffmpeg-skill — kajisho5

- Repo: https://github.com/kajisho5/ffmpeg-skill
- Licence: MIT (see `skills/ffmpeg-skill/LICENSE`)
- Location here: `skills/ffmpeg-skill/`
- What we use it for: the reference for the ffmpeg filter graphs the
  director generates (Ken Burns moves, caption overlays, fades,
  `xfade` assembly, loudness and probe checks).
- Unchanged statement: `SKILL.md`, `README.md`, `LICENSE`,
  `scripts/`, `references/`, `templates/`, `examples/`, `bin/`,
  `mcp/` and `skills/` are byte-for-byte upstream. Upstream is a
  large repo (718 files; the tarball is about 55 MB, mostly demo
  footage and site media), so the media-heavy and repo-maintenance
  parts were not copied: `demos/` (~20 MB of footage), `site/`
  (~17 MB), `docs/` (~15 MB), `assets/`, `tests/`, `evals/`,
  `fuzz/`, `benchmarks/`, `brand/`, `CHANGELOG.md`, and the
  `.claude/` / `.github/` / plugin config folders. Nothing that was
  copied was modified; get the full repo from the link above.

### manim_skill — Adithya S Kolavi (adithya-s-k)

- Repo: https://github.com/adithya-s-k/manim_skill
- Licence: MIT (see `skills/manim/LICENSE`; the two best-practices
  skills also carry their own `LICENSE.txt`)
- Location here: `skills/manim/`, upstream structure kept, so the
  three skills live at `skills/manim/skills/manim-composer/`,
  `skills/manim/skills/manimce-best-practices/` and
  `skills/manim/skills/manimgl-best-practices/`
- What we use it for: Manim scene composition and best practices for
  the director's code-rendered diagram shot.
- Unchanged statement: the whole upstream repo is copied as-is
  (about 240 KB tarball); no file was edited.

### polli — Pollinations

- Source: https://gen.pollinations.ai/.well-known/agent-skills/polli/SKILL.md
- Licence: published by Pollinations as its official agent skill;
  credited to Pollinations here.
- Location here: `skills/polli/SKILL.md`
- What we use it for: generating images, narration and (optionally)
  clips through the Pollinations API / `polli` CLI, checking balance
  and models, and managing the hosted agent.
- Unchanged statement: copied verbatim from the URL above on
  2026-12-15.

## Credited, not vendored

### HyperFrames — HeyGen (heygen-com)

- Repo: https://github.com/heygen-com/hyperframes
- Licence: Apache-2.0
- Decision: not vendored, credited as inspiration. Evidence: the
  upstream tarball is about 122 MB with 13,452 files — a full
  framework monorepo (`packages/` alone is 7,964 files), not a
  self-contained skill. Its main skill
  (`skills/hyperframes/`, 108 files, ~1.2 MB) drives the HyperFrames
  CLI/renderer (npm package, Node.js >= 22), so copying the skill
  text without the renderer would not run. The idea we take from it
  is the same one it is built on: write code (in our case ffmpeg
  filter graphs and Manim scenes instead of HTML), render video.
  Install it from upstream if you want it:
  `npx skills add heygen-com/hyperframes`.

### ViMax — HKUDS

- Repo: https://github.com/HKUDS/ViMax
- Licence: MIT
- Idea credited: planning a video as an explicit shot list before
  generating anything. Our planner follows that shape (shots with
  narration, image prompt, shot type, camera motion), implemented
  from scratch for Pollinations models. No ViMax code is included.

### Code2Video — showlab

- Repo: https://github.com/showlab/Code2Video
- Licence: MIT
- Idea credited: render with generated code, then look at the
  result and fix it. Our visual-check loop (extract frames, ask a
  vision model, re-render once with the fix) follows that pattern,
  implemented from scratch. No Code2Video code is included.

## Prior art on Pollinations

- Floret (`apps/floret` in pollinations/pollinations) already chains
  model-generated video clips with keyframe continuity, TTS and
  bash/ffmpeg. Video Director differs by rendering shots with
  generated code (ffmpeg/Manim) instead of generated clips, and by
  the visual-check fix loop. Generated clips here are an optional
  extra, not the core path.
- idea-to-video and similar prompt-to-clip apps: same distinction —
  this is a code compositor with a shot plan and a self-check, not a
  clip stitcher.

No AGPL code and no Remotion anywhere in this repo.
