# Problems report — building a Video Director on the hosted agent platform

Quest #22497 asks for a problems report. Everything below was hit for real
while building this repo on 2026-12-15, mostly by running the hosted
agent's exact tool sequence locally first
(`examples/hosted-agent-simulation/`, logs kept per run). Each item has
steps to reproduce and a suggested fix. Ordered by impact.

## 1. No quest-credit video model exists, so the "optional clips" path can't be demonstrated on quest credit

The quest says video models use paid credit and clips are "optional paid
extras", but acceptance criterion 4 still asks for "a demonstrated optional
path using generated clips". A quest entrant who only has quest credit
cannot produce that demonstration:

- `GET https://gen.pollinations.ai/models` lists 522 models; 37 output
  video and **all 37 are `paid_only: true`** (cheapest text-to-video:
  `alibaba/wan-2.2-fast` at 0.01 Pollen/sec).
- Calling it anyway is refused before generation:

  ```
  generateVideo {model: "alibaba/wan-2.2-fast", duration: 4}
  -> ERROR Your paid balance is empty, and this model uses the paid
     balance only. Top up (https://enter.pollinations.ai/top-up?...)
  ```

  (simulation runs 2–4, `simulation-log*.md`.)

Our agent implements the clip path for real, logs the refusal in its
reply, and falls back to a code-rendered shot; a caller with paid credit
gets a real clip from the same code. But the demonstration itself is
blocked by the billing boundary, not by anything an entrant can fix.

Suggested fix: make one small/fast video model quest-credit eligible
(even heavily rate-limited), or state in the quest that a logged refusal
plus fallback counts as demonstrating the optional path.

## 2. `listModels` cannot see video models at all

The pollinations MCP tool descriptions tell agents to call `listModels`
before claiming a model is unavailable, and `generateVideo` says "Use
listModels with type=video". But:

- `listModels {type: "video"}` returns `[]`.
- `listModels {}` returns 194 models with **no video category at all**
  (152 text, 14 image, 12 audio, 9 embedding, 4 decision, 3 realtime),
  while `GET /models` lists 522 including the 37 video models.
- So the documented discovery path makes every video model look
  nonexistent. We only found the correct id (`alibaba/wan-2.2-fast`) via
  the REST catalog. The bare name `wan-2.2-fast` is rejected with
  `Unknown video model "wan-2.2-fast". Did you mean: ?` — note the empty
  suggestion, and that the catalog's alias list for this model
  (`wan2.2`, `wan-2.2`, `wan-fast`) doesn't include the bare name either.
- `generateVideo`'s schema says the default model is `veo`, which is not
  a canonical id in either catalog, so the default is undiscoverable too.

Suggested fix: include video models in `listModels` (and honor
`type: "video"`); populate the "Did you mean" suggestion; document the
default model's canonical id.

## 3. The ffmpeg MCP container has no fonts, so `drawtext` captions always fail

Any `drawtext` filter without an explicit `fontfile=` dies:

```
[Parsed_drawtext_3] Cannot find a valid font for the family Sans
[AVFilterGraph] Error initializing filters
```

(simulation run 2.) Captions/titles are basic video work, so this bites
everyone. Workaround we shipped: pass a TTF as an extra `runFfmpeg`
source and point `fontfile=inputN` at it — which works, but depends on a
third-party font URL staying up.

Suggested fix: install one font (e.g. DejaVu Sans) in the ffmpeg
container, or document the fontfile-as-source workaround in the tool
description.

## 4. `runFfmpeg` sources silently require a `Content-Length`

The same font workaround first failed with `Source media size is
unavailable` when the font was hosted on jsDelivr, which serves the file
fine but without a `Content-Length` header on HEAD. Nothing in the tool
description mentions this requirement, and the error doesn't say which
source or why. Switching to a host that sends `Content-Length`
(raw.githubusercontent.com) fixed it (runs 3 → 4).

Suggested fix: accept chunked/no-length sources up to the size cap, or
name the offending source and the missing header in the error.

## 5. The 1024-character per-argument limit makes `filter_complex` composition tight

`runFfmpeg` caps each `args` string at 1024 characters (in the schema,
but easy to miss). A modest 3-shot graph — scale, zoompan, caption,
fades, concat — exceeded it on the first attempt:

```
Input validation error: args.21: Too big: expected string to have
<=1024 characters
```

(simulation run 1.) We fit by shortening chains (no 2x pre-scale, terse
drawtext), but a 5–6 shot video with transitions would not fit in one
call and would have to spend extra MCP calls rendering segments first —
against the 16-call/request agent cap.

Suggested fix: raise the per-arg cap for `filter_complex`-style args
(e.g. 8192), or accept a `filterComplex` field separate from `args`.

## 6. Code-agent runtime helpers are under-documented

`BUILD_YOUR_OWN_AGENT.md` names `pollinations(path, init)`,
`mcp(server, tool, arguments)`, `mcp.listTools(server)` and `request`,
but doesn't say:

- what `mcp()` returns (raw MCP result? unwrapped content?) or throws on
  tool errors — we defensively parse every nested shape;
- whether direct `mcp()` calls count against the 16-calls/request cap
  that is documented for `mcp.tools()`;
- what base `pollinations()` paths resolve against, or whether it returns
  a fetch `Response`;
- how to read the caller's prompt from `request` for both Chat
  Completions and Responses shapes.

We engineered around all four (count direct calls against the cap,
shape-agnostic parsing, try/catch around body reads), but each is a
guess that can only be verified after publishing.

Suggested fix: one typed example showing return values and error
behavior for each helper, plus an explicit statement on the call cap.

## 7. Image size requests are silently resized

`generateImage {model: "black-forest-labs/flux.1-schnell", size:
"1280x720"}` returned a 1024x576 JPEG (same aspect, smaller). No warning
in the result. Fine for us (we upscale in ffmpeg), but an agent that
trusts the requested size will compose at the wrong resolution.

Suggested fix: echo the actual dimensions in the tool result (the REST
response already carries metadata the MCP result could include).

## 8. Identical compose jobs vary 10s → 53s against a 110s deadline

The same 3-shot 1280x720 compose took 48s, 20s, 53s and 22s across runs
1–4. `runFfmpeg` shares a 110-second deadline between source downloads
and processing, so a slightly longer or higher-resolution video risks
timing out nondeterministically, with no progress signal.

Suggested fix: expose queue/processing timing in the result, or allow
an async job mode for `runFfmpeg` like generation tools have
(`async` + `getGenerationJob`).

## 9. Finished-video links expire after ~30 days

Media-store links (including `runFfmpeg` output) use a 30-day lifecycle.
For an agent whose whole job is "return an MP4 link", the deliverable
quietly rots; our agent now warns callers to download it. A longer or
refreshable lifetime for agent-produced outputs would help, or at least
an expiry timestamp in the tool result.

## 10. Code-agent replies must satisfy an undocumented terminal-response shape

First live call to our deployed agent (2026-12-16) returned a plain
OpenAI chat-completion object with zero usage; the gateway rejected
it with HTTP 502, "Responses provider returned an invalid terminal
response", even though the agent itself ran fine. The same call also
showed the prompt arriving in a shape our parser initially missed
(it saw an empty prompt and replied with usage instructions).
Returning both chat-completion and Responses fields (`output` with
an `output_text` part, `status: "completed"`) plus estimated
non-zero usage made the identical call succeed (HTTP 200, finished
video, 7 MCP calls). Full log:
`examples/hosted-agent-simulation/live-call-log.md`.

Suggested fix: document the exact request body a code agent
receives and the exact response shape the gateway validates, ideally
with a minimal hello-world agent in the docs.

---

### Not a platform problem (for honesty)

Our build VM's network truncated large `gen.pollinations.ai` responses
mid-body in Node/Python HTTP clients (curl `--http1.1` was fine). That
is our environment, not Pollinations, and is excluded from the list
above; it only affected how the local simulation transports requests.
