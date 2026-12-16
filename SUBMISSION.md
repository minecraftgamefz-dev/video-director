# Submission values — quest #22497 Video Director

Exact values for the Pollinations app-submission form
(`APP-SUBMISSION` issue). Field names and valid values checked
against `operations/app-management/ingestion/submission.js` in
pollinations/pollinations on 2026-12-15.

| Field | Value |
|---|---|
| App Name | Video Director |
| App Description | Turn a prompt into a narrated MP4 rendered by code it writes itself: shot plan, Pollinations images + voice, ffmpeg/Manim shots, vision self-check. Quest credit by default. |
| App URL | *(leave empty)* |
| GitHub Repository URL | `https://github.com/minecraftgamefz-dev/video-director` *(placeholder — replace with the real repo URL once created; repo must be created after 2026-12-14)* |
| App Category | `video_audio` |
| Platform | `api` |
| App Language | `en` |
| Discord Username | V0idStic |
| Quest | #22497 |
| Screenshot | `screenshot.png` in this repo (1280×720 PNG, 339 KB, real captioned frame from examples/01-moon-phases). Upload it in the form's Screenshot field, or link the raw URL: `https://raw.githubusercontent.com/minecraftgamefz-dev/video-director/main/screenshot.png` |

Notes for whoever submits:

- Description is 172 characters (form limit 200, minimum 20).
  Do not paste markdown into it — the parser strips `|`, backticks
  and angle brackets anyway.
- Valid categories are: `image`, `video_audio`, `writing`, `chat`,
  `games`, `learn`, `bots`, `build`, `business`. Valid platforms:
  `web`, `android`, `ios`, `desktop`, `cli`, `discord`, `telegram`,
  `browser-ext`, `library`, `api`. `video_audio` + `api` fits: it
  is a skill bundle plus a hosted code agent, not a website. If the
  form's dropdown labels differ, pick the ones that map to these
  values.
- App URL stays empty on purpose: there is no hosted web app. The
  repo URL alone satisfies the form ("App URL, GitHub Repository
  URL, or both"). Do not put the agent model name in App URL.
- The README already carries the required Pollinations badge
  (`badge-made-with.svg`, copied from
  `packages/ui/src/brand/badge-made-with.svg`).
- Screenshot: `screenshot.png` is a real captioned frame from
  examples/01-moon-phases, 1280×720 PNG, 339 KB (≤5 MB). Verified
  2026-12-16; pipeline tests 35/35 and agent helper tests 8/8 re-run green.
- Hosted agent: model name pattern
  `minecraftgamefz-dev/video-director`. It may be private until the
  entry is approved and we are added as a community publisher —
  that is expected per the quest text, not a blocker to submit.

## Problems-report issue plan

After submitting, open a separate issue on pollinations/pollinations
reporting the platform problem we hit, in plain contributor voice:

- Title idea: "No quest-credit video model: optional generated-clip
  path cannot be demonstrated on quest credit (#22497)"
- Body: what we tried (cheapest video model via the optional clip
  shot on a quest-credit balance), what happened (refused — all 37
  video models are `paid_only: true` as of 2026-12-15, cheapest
  ~0.007–0.01 Pollen/sec), why it matters (quest #22497 criterion 4
  asks for a demonstrated optional clips path, but a quest-credit
  entrant cannot demonstrate a successful clip), what we did instead
  (implemented the path for real, logged the refusal, fell back to a
  code-rendered shot; a caller with paid credit gets a real clip
  unchanged), and the fix suggestion (make one small/fast video
  model quest-credit eligible, or clarify that a logged refusal +
  fallback satisfies the criterion).
- Link the submission issue and the example run log that contains
  the refusal. Keep it factual; no complaint about the reward.
