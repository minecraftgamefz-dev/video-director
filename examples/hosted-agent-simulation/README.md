# Hosted-agent simulation

`agent.ts` at the repo root is a Pollinations hosted code agent. Publishing
it needs the public repo to exist plus a keys-permission grant, so before
that we proved the orchestration locally: `simulate.mjs` runs the exact
same tool sequence `agent.ts` runs inside the hosted runtime (it imports
the agent's own `parsePlan` / `buildComposeArgs` helpers, so the two can't
drift apart):

1. plan shots with a quest-credit text model (`openai/gpt-5.4-nano`)
2. generate 3 shot images (`black-forest-labs/flux.1-schnell`) and one TTS
   narration track (`openai/tts-1`) via the pollinations MCP server
3. probe narration duration (ffmpeg MCP `probeMedia`)
4. optional generated-clip attempt (`alibaba/wan-2.2-fast`) — refused on
   quest credit, logged, falls back to a code-rendered shot
5. compose with ffmpeg MCP `runFfmpeg` (Ken Burns zoom, captions, fades,
   narration muxed, 1280x720 MP4)
6. extract a mid-video frame and vision-check it; re-render once if bad

Run it (reads the polli CLI key from `~/.pollinations/credentials.json`,
never prints it; costs well under 0.01 Pollen on quest credit):

```bash
node examples/hosted-agent-simulation/simulate.mjs ["your video prompt"]
node examples/hosted-agent-simulation/test-helpers.mjs   # offline unit tests
```

Latest successful run (`simulation-log.md`): 8 MCP calls of the 16/request
cap, 45s wall, vision check passed, finished video
https://media.pollinations.ai/b396ad30-ca13-4d5e-a455-5d1fe24be240
(hosted links expire after ~30 days). Earlier runs are kept as
`simulation-log-run{1,2,3}.*` — they are the evidence trail for
`PROBLEMS.md` (black frames, missing container fonts, arg-length limit).

Note on transport: the script shells out to `curl --http1.1` because the
build VM's network truncated large `gen.pollinations.ai` responses in
Node/Python HTTP clients. That is a local network quirk, not a platform
limit. Generation POSTs are deliberately not auto-retried: a retry after
a dropped response could bill twice.
