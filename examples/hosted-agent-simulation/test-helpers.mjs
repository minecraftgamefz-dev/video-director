// Offline unit tests for agent.ts pure helpers. No network, no spend.
// Run: node examples/hosted-agent-simulation/test-helpers.mjs
import { readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import assert from "node:assert";

// agent.ts is plain JS; copy to .mjs so Node can import it.
const here = dirname(fileURLToPath(import.meta.url));
const src = readFileSync(join(here, "../../agent.ts"), "utf8");
const tmp = join(tmpdir(), "video-director-agent.mjs");
writeFileSync(tmp, src);
const agent = await import(pathToFileURL(tmp).href);

let passed = 0;
function check(name, fn) {
  fn();
  passed++;
  console.log(`ok - ${name}`);
}

check("parsePlan reads fenced JSON", () => {
  const p = agent.parsePlan(
    '```json\n{"title":"T","shots":[{"imagePrompt":"a","caption":"c1","narration":"n1"}]}\n```',
    "topic",
  );
  assert.equal(p.title, "T");
  assert.equal(p.shots.length, 3);
  assert.equal(p.shots[0].imagePrompt, "a");
  assert.match(p.shots[1].imagePrompt, /topic/); // fallback fills gaps
  assert.equal(p.planned, true);
});

check("parsePlan survives garbage", () => {
  const p = agent.parsePlan("no json here", "cats");
  assert.equal(p.planned, false);
  assert.equal(p.shots.length, 3);
  assert.match(p.shots[0].narration, /cats/);
});

check("escapeDrawtext escapes ffmpeg specials", () => {
  assert.equal(agent.escapeDrawtext("a:b'c%d[e]"), "a\\:b\\'c\\%d\\[e\\]");
});

check("buildComposeArgs shape: 3 stills + audio, concat, captions", () => {
  const args = agent.buildComposeArgs({
    shotCount: 3, shotSeconds: 5, captions: ["One", "Two", "Three"], clipShot: -1, fontInput: 4,
  });
  assert.deepEqual(args.slice(0, 4), ["-loop", "1", "-i", "input0"]);
  assert.ok(args.includes("input3")); // narration is last input
  const fc = args[args.indexOf("-filter_complex") + 1];
  assert.match(fc, /zoompan/);
  assert.match(fc, /drawtext=fontfile=input4:text='Two'/);
  assert.match(fc, /concat=n=3:v=1:a=0/);
  assert.ok(args.includes("libx264"));
});

check("buildComposeArgs clip shot is not looped, captions optional", () => {
  const args = agent.buildComposeArgs({
    shotCount: 3, shotSeconds: 4, captions: null, clipShot: 0,
  });
  assert.deepEqual(args.slice(0, 2), ["-i", "input0"]);
  const fc = args[args.indexOf("-filter_complex") + 1];
  assert.doesNotMatch(fc, /drawtext/);
  assert.match(fc, /trim=duration=4/);
});

check("extractUrl digs through MCP result shapes", () => {
  assert.equal(
    agent.extractUrl({ content: [{ type: "text", text: "done https://media.pollinations.ai/abc123 ok" }] }),
    "https://media.pollinations.ai/abc123",
  );
  assert.equal(agent.extractUrl({ url: "https://x.example/v.mp4" }), "https://x.example/v.mp4");
  assert.equal(agent.extractUrl({ content: [{ type: "text", text: "no link" }] }), null);
});

check("userPromptFrom handles chat + responses shapes", () => {
  assert.equal(
    agent.userPromptFrom(JSON.stringify({ messages: [{ role: "user", content: "hi" }] })),
    "hi",
  );
  assert.equal(agent.userPromptFrom({ input: "make a video" }), "make a video");
  assert.equal(agent.userPromptFrom("not json"), "");
});

check("filter_complex fits runFfmpeg 1024-char arg limit", () => {
  const args = agent.buildComposeArgs({
    shotCount: 3, shotSeconds: 5,
    captions: ["A fairly long caption here", "Second caption text", "Third one"],
    clipShot: -1, fontInput: 4,
  });
  for (const a of args) assert.ok(a.length <= 1024, `arg too long: ${a.length}`);
  assert.ok(!args.includes("-t")); // zoompan d= sets still duration
});

console.log(`\n${passed} tests passed`);
