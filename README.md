# Video Director

[![Made with Pollinations](badge-made-with.svg)](https://pollinations.ai)

Turn a one-line prompt into a finished, narrated MP4 — by writing
code, not by stitching generated clips. A text model plans the
shots, Pollinations generates the images and narration, and then the
director writes the code that renders every shot: ffmpeg filter
graphs for title/image shots (Ken Burns moves, burned-in captions,
fades, `xfade` transitions) and a generated Manim scene for the
diagram shot. Before delivering, it extracts frames from its own
output, asks a vision model to critique them, and re-renders once
with the fix if something is wrong. The generated render code ships
with every run, so each video is reproducible from its assets.

Built for Pollinations quest #22497.

## Example videos

Two finished runs live in [`examples/`](examples/), each with the
video, the shot plan, the generated render code, the run log
(including the visual-check verdict and any self-fix) and a cost
breakdown:

- [`examples/01-moon-phases/`](examples/01-moon-phases/) — "Why the
  Moon changes shape", 39.8s, 0.028 Pollen
- [`examples/02-sourdough/`](examples/02-sourdough/) — "How a
  sourdough loaf rises", 47.7s, 0.028 Pollen

Each is in its own numbered folder under `examples/` with a
`video.mp4` inside.

(`examples/hosted-agent-simulation/` is the offline test harness for
the hosted agent, not a video.)

## What's in here

- `skills/video-director/` — the director skill and pipeline
  (`scripts/director.py` runs plan → assets → code-render →
  assemble → visual check → deliver).
- `skills/ffmpeg-skill/`, `skills/manim/`, `skills/polli/` —
  upstream skills bundled unchanged, with their licences. See
  [CREDITS.md](CREDITS.md) for who wrote what and what was left out.
- `agent.ts` — the same director as a hosted Pollinations code
  agent (below).
- `examples/` — finished videos with prompts, code, logs and costs.

## Install as a skill bundle

```bash
npx skills add minecraftgamefz-dev/video-director
```

That installs the skills in `skills/` (video-director, ffmpeg-skill,
the Manim skills and polli) into your agent. You also need
`ffmpeg`/`ffprobe` and Python 3.10+. Sign-in is
[Pollinations Pay](https://github.com/pollinations/pollinations/blob/main/BRING_YOUR_OWN_POLLEN.md):
on the first run the director prints a link, you approve a scoped
key in your browser (text/image/audio/video models, $5 budget,
30 days — all changeable on the consent screen, revocable any time
at [enter.pollinations.ai](https://enter.pollinations.ai)), and
generation is charged to your own balance. No key to create or
paste. Manim is optional: with it, the diagram shot is a Manim
scene; without it, the same spec is drawn as PIL animation frames.

Run the pipeline directly:

```bash
python3 skills/video-director/scripts/director.py "Why the Moon changes shape" \
    --out examples/my-video --try-clip
```

## Hosted agent

The director also runs as a hosted Pollinations code agent
(`agent.ts` in this repo), so there is nothing to install: sign in
to Pollinations and call it like any other model, with the model
name `minecraftgamefz-dev/video-director` — for example from the
Pollinations playground, or with the token Pollinations Pay issued
your app. The agent runs on Pollinations' side and calls the image,
narration and vision models itself; the caller never hands it a
key of their own.

It plans 3 shots, generates the images and narration, composes a
1280×720 MP4 with the ffmpeg MCP, checks a frame with a vision
model, and replies with the MP4 link, the shot plan and a cost
summary. The caller pays for the model and MCP calls at catalog
rates; the agent itself sets no price. (While the quest entry is
under review the agent may still be private — it goes public when
Pollinations approves the entry.)

## Cost, honestly

The default path runs entirely on quest credit: images
(`black-forest-labs/flux.1-schnell`, 0.002 Pollen each), narration
(`openai/tts-1`), planning and the vision check (a quest-credit text
model), and local ffmpeg/Manim rendering. A finished video costs
roughly 0.03–0.06 Pollen; see `costs.md` in each example folder for
the real numbers.

Model-generated clips are an optional extra (`--try-clip`, or ask
the hosted agent for clips). Be aware: today every video model on
Pollinations is paid-credit only — there is no quest-credit video
model — so on a quest-credit balance that one shot is refused by
the platform, the refusal is logged, and the shot falls back to the
code-rendered version. If you have paid credit, the same path
generates a real clip with the cheapest video model and uses it
unchanged. Nothing in the default path ever needs paid credit.

## Credits

Upstream skills and ideas are credited in [CREDITS.md](CREDITS.md):
ffmpeg-skill (kajisho5, MIT), manim_skill (Adithya S Kolavi, MIT),
the polli skill (Pollinations), HyperFrames (HeyGen, Apache-2.0,
inspiration — too large to bundle), ViMax (HKUDS, MIT, shot
planning) and Code2Video (showlab, MIT, render-then-check).
