# Hosted agent live call — 2026-12-16

First live call to the deployed code agent
(`community/minecraftgamefz-dev/video-director`, private until
publisher access) via `POST https://gen.pollinations.ai/v1/chat/completions`
on quest credit. This verifies the undocumented `mcp()` /
`pollinations()` helper shapes end to end on the hosted runtime,
not just in local simulation.

Prompt: "Make a very short video, about 10 seconds, explaining why
the sky is blue."

Result: HTTP 200 in 67s. Finished video:
https://media.pollinations.ai/84033e9c-7ed0-4e44-bc60-b6738bddd275
(media links expire in ~30 days; the two example MP4s in this repo
are the durable evidence.)

- 3 shots, 4.6s each, narration + captions, vision check passed
  ("frame looks fine")
- 7 MCP calls (cap 16/request): 3× generateImage
  (black-forest-labs/flux.1-schnell), generateAudio, probeMedia,
  2× runFfmpeg; plus plan + vision-check chat calls
- Estimated cost ~0.0114 Pollen; balance moved 28.5325 → 28.5226
  (actual ~0.0099), Paid balance untouched at $0

Two platform quirks found on the way (see PROBLEMS.md): the first
deployed version returned a plain chat-completion shape with zero
usage and the gateway rejected it with 502 "Responses provider
returned an invalid terminal response"; returning both
chat-completion and Responses fields with estimated usage fixed it.
The runtime also delivers the prompt in a shape where defensive
parsing (messages / input string / input items / prompt) is needed.
