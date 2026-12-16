// Local simulation of the hosted Video Director agent (../../agent.ts).
//
// Publishing the code agent needs a keys-permission grant we don't have yet,
// so this script runs the exact same tool sequence agent.ts would run
// inside the hosted runtime, from a laptop instead:
//   plan (chat) -> 3 images + TTS (pollinations MCP) -> probe (ffmpeg MCP)
//   -> optional clip attempt (pollinations MCP, expected to be refused on
//      quest credit) -> compose (ffmpeg MCP) -> frame + vision check.
//
// Auth: reads the API key from ~/.pollinations/credentials.json (the polli
// CLI login) and never prints it. Transport uses curl: from the build VM,
// Node/Python HTTP clients repeatedly truncated large gen.pollinations.ai
// responses mid-body while curl --http1.1 did not (a local network quirk,
// not a platform limit — see PROBLEMS.md). Generation POSTs are NOT
// retried automatically: a retry after a dropped response could bill twice.
//
// Usage: node simulate.mjs ["video prompt"]   (default prompt below)
// Writes simulation-log.json + simulation-log.md next to this file.
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const KEY = JSON.parse(
  readFileSync(join(homedir(), ".pollinations/credentials.json"), "utf8"),
).apiKey;
const PROMPT = process.argv[2] ||
  "a 15-second video about a lighthouse keeper who befriends a storm, with generated clips";

// Reuse agent.ts pure helpers so the simulation cannot drift from the agent.
const agentSrc = readFileSync(join(here, "../../agent.ts"), "utf8");
const tmpAgent = join(here, ".agent-under-test.mjs");
writeFileSync(tmpAgent, agentSrc);
const { parsePlan, buildComposeArgs, extractUrl, extractText } =
  await import(tmpAgent);

const log = [];
let mcpCalls = 0;
const t00 = Date.now();
function record(step, detail, seconds) {
  const line = { step, detail, seconds: +seconds.toFixed(2) };
  log.push(line);
  console.log(`[${step}] ${detail} (${line.seconds}s)`);
}

function curlJson(url, body) {
  const out = execFileSync("curl", [
    "-sS", "--http1.1", "--max-time", "300", "-X", "POST", url,
    "-H", `Authorization: Bearer ${KEY}`,
    "-H", "Content-Type: application/json",
    "-H", "Accept: application/json, text/event-stream",
    "--data-binary", JSON.stringify(body),
  ], { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
  const last = out.trim().split("\n").pop().replace(/^data:\s*/, "");
  return JSON.parse(last);
}

function mcp(server, tool, args) {
  mcpCalls++;
  const t0 = Date.now();
  const res = curlJson(`https://gen.pollinations.ai/mcp/${server}`, {
    jsonrpc: "2.0", id: mcpCalls, method: "tools/call",
    params: { name: tool, arguments: args },
  });
  const seconds = (Date.now() - t0) / 1000;
  if (res.error) {
    record(`mcp ${server}.${tool}`, `JSON-RPC error: ${JSON.stringify(res.error).slice(0, 300)}`, seconds);
    throw new Error(JSON.stringify(res.error).slice(0, 300));
  }
  const result = res.result;
  const text = extractText(result).replace(/\s+/g, " ").slice(0, 300);
  record(`mcp ${server}.${tool}`, `${result?.isError ? "ERROR " : ""}${text}`, seconds);
  if (result?.isError) throw new Error(text);
  return result;
}

function chat(messages, label) {
  const t0 = Date.now();
  const data = curlJson("https://gen.pollinations.ai/v1/chat/completions", {
    model: "openai/gpt-5.4-nano", messages,
  });
  const content = data?.choices?.[0]?.message?.content || "";
  record(`chat ${label}`, content.replace(/\s+/g, " ").slice(0, 240),
    (Date.now() - t0) / 1000);
  if (data.error) throw new Error(JSON.stringify(data.error).slice(0, 300));
  return content;
}

// Balance before (simulation-only call; not part of agent.ts budget).
let balanceBefore = null;
try {
  balanceBefore = extractText(mcp("pollinations", "getBalance", {}));
  mcpCalls--; // don't count sim-only discovery against the agent budget
} catch (e) {
  record("getBalance", `unavailable: ${e.message.slice(0, 160)}`, 0);
}

// 1. Plan.
const rawPlan = chat([
  {
    role: "system",
    content:
      "You direct very short narrated videos. Reply with ONLY JSON: " +
      '{"title": string, "shots": [{"imagePrompt": string, ' +
      '"caption": string (max 6 words), "narration": string ' +
      "(one spoken sentence, max 22 words)}]} with exactly 3 shots. " +
      "Image prompts: concrete, cinematic, no text in image.",
  },
  { role: "user", content: PROMPT },
], "plan");
const plan = parsePlan(rawPlan, PROMPT);

// 2. Images + narration.
const imageUrls = [];
for (let i = 0; i < 3; i++) {
  const r = mcp("pollinations", "generateImage", {
    prompt: plan.shots[i].imagePrompt,
    model: "black-forest-labs/flux.1-schnell",
    size: "1280x720",
  });
  imageUrls.push(extractUrl(r));
}
const narrationText = plan.shots.map((s) => s.narration).join(" ");
const audioUrl = extractUrl(mcp("pollinations", "generateAudio", {
  text: narrationText, model: "openai/tts-1", voice: "alloy",
  response_format: "mp3",
}));

// Probe narration duration.
let shotSeconds = 5;
try {
  const probe = mcp("ffmpeg", "probeMedia", { source: audioUrl });
  const m = extractText(probe).match(/"duration"\s*:\s*"?([\d.]+)/);
  if (m) shotSeconds = Math.min(10, Math.max(3, parseFloat(m[1]) / 3));
} catch { /* keep 5s */ }
record("timing", `shotSeconds=${shotSeconds.toFixed(2)}`, 0);

// 3. Optional clip attempt — expected refusal on quest credit.
let clipShot = -1;
const sources = [...imageUrls, audioUrl];
let clipRefusal = null;
try {
  const r = mcp("pollinations", "generateVideo", {
    prompt: plan.shots[0].imagePrompt, model: "alibaba/wan-2.2-fast",
    duration: Math.round(shotSeconds), aspectRatio: "16:9", audio: false,
  });
  const clipUrl = extractUrl(r);
  if (clipUrl) { sources[0] = clipUrl; clipShot = 0; }
} catch (e) {
  clipRefusal = e.message;
  record("clip fallback", "refused as expected on quest credit; shot 1 stays code-rendered", 0);
}

// 4. Compose.
function compose(captions) {
  const FONT_URL =
    "https://raw.githubusercontent.com/googlefonts/roboto/main/src/hinted/Roboto-Regular.ttf";
  const r = mcp("ffmpeg", "runFfmpeg", {
    sources: captions ? [...sources, FONT_URL] : sources,
    args: buildComposeArgs({
      shotCount: 3, shotSeconds, captions, clipShot,
      fontInput: sources.length,
    }),
    outputExtension: "mp4",
  });
  return extractUrl(r);
}
let videoUrl = null;
try {
  videoUrl = compose(plan.shots.map((s) => s.caption));
} catch (e) {
  record("compose retry", `with captions failed (${e.message.slice(0, 160)}); retrying without`, 0);
  videoUrl = compose(null);
}

// 5. Visual check.
let verdict = "not run";
try {
  const frameUrl = extractUrl(mcp("ffmpeg", "runFfmpeg", {
    sources: [videoUrl],
    args: ["-ss", String((shotSeconds * 3) / 2), "-i", "input0",
      "-frames:v", "1", "-q:v", "3"],
    outputExtension: "jpg",
  }));
  verdict = chat([{
    role: "user",
    content: [
      {
        type: "text",
        text: `This frame is from a short video titled "${plan.title}". ` +
          'Answer with ONLY JSON: {"ok": boolean, "issue": string}. ' +
          "ok=false only for a serious problem: black/blank frame, " +
          "caption unreadable or cut off, or image unrelated to the title.",
      },
      { type: "image_url", image_url: { url: frameUrl } },
    ],
  }], "vision check");
  const parsed = JSON.parse(verdict.match(/\{[\s\S]*\}/)[0]);
  if (parsed.ok === false) {
    record("vision fix", `issue: ${parsed.issue}; re-composing without captions`, 0);
    videoUrl = compose(null) || videoUrl;
  }
} catch (e) {
  verdict = `check failed: ${e.message.slice(0, 200)}`;
  record("vision check", verdict, 0);
}

// Balance after.
let balanceAfter = null;
try {
  balanceAfter = extractText(mcp("pollinations", "getBalance", {}));
  mcpCalls--;
} catch { /* already recorded pattern */ }

const result = {
  prompt: PROMPT, title: plan.title, shots: plan.shots,
  imageUrls, audioUrl, videoUrl, shotSeconds, clipShot, clipRefusal,
  visionVerdict: verdict, mcpCallsAgentBudget: mcpCalls,
  wallSeconds: +((Date.now() - t00) / 1000).toFixed(1),
  balanceBefore, balanceAfter, log,
};
writeFileSync(join(here, "simulation-log.json"), JSON.stringify(result, null, 2));
writeFileSync(join(here, "simulation-log.md"), [
  `# Hosted-agent simulation run`,
  ``,
  `- Prompt: ${PROMPT}`,
  `- Title: ${plan.title}`,
  `- Video: ${videoUrl}`,
  `- Images: ${imageUrls.join(", ")}`,
  `- Narration: ${audioUrl}`,
  `- MCP calls (agent budget): ${mcpCalls} of 16`,
  `- Wall time: ${result.wallSeconds}s`,
  `- Clip attempt refusal: ${clipRefusal || "(clip generated)"}`,
  `- Vision verdict: ${verdict}`,
  `- Balance before: ${balanceBefore}`,
  `- Balance after: ${balanceAfter}`,
  ``,
  `## Log`,
  ...log.map((l) => `- [${l.step}] ${l.detail} (${l.seconds}s)`),
  ``,
].join("\n"));
console.log(`\nVIDEO: ${videoUrl}\nMCP calls: ${mcpCalls}/16, wall ${result.wallSeconds}s`);
