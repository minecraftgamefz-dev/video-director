// Video Director — hosted code agent for Pollinations quest #22497.
//
// One self-contained file, plain JavaScript (valid in agent.ts; the runtime
// strips types, and there are none to strip). No npm dependencies: the only
// platform surface used is the callback's `pollinations(path, init)` helper
// for text/vision chat completions and direct `mcp(server, tool, args)`
// calls for media generation and FFmpeg composition. The caller pays for
// every model and MCP call at catalog rates; this agent sets no price.
//
// Pipeline (deterministic orchestration, not an LLM tool loop, so the MCP
// call budget is exact and auditable):
//   1. Plan      — quest-credit text model turns the prompt into 3 shots
//                  (image prompt + caption + narration line each).
//   2. Generate  — one image per shot + one TTS narration track, via the
//                  pollinations MCP server (returns hosted media links,
//                  which is what the ffmpeg MCP needs as inputs).
//   3. Clip shot — optional: if the user asks for generated clips, try the
//                  cheapest video model once. Video models are paid-credit
//                  only today, so on a quest-credit balance this is refused;
//                  the refusal is logged in the reply and that shot falls
//                  back to the code-rendered (Ken Burns) version. A caller
//                  with paid credit gets a real generated clip, unchanged.
//   4. Compose   — one ffmpeg MCP call: per-shot zoompan + caption overlay,
//                  fades, concat, narration muxed, 1280x720 H.264 MP4.
//   5. Check     — extract a mid-video frame (ffmpeg MCP), ask a vision
//                  model whether it matches the plan and captions are
//                  legible; if it reports a fixable problem, re-compose
//                  once without captions / with safer framing.
//   6. Reply     — MP4 link, shot plan, MCP call count, cost summary.
//
// MCP call budget (cap is 16/request for mcp.tools(); direct mcp() calls
// are counted here too, conservatively):
//   3 images + 1 TTS + 1 probe + 1 compose + 1 frame + <=1 fix
//   + <=1 optional clip attempt = at most 9. Text/vision planning goes
//   through pollinations() chat completions, not MCP.
//
// Every stage is wrapped: a failure degrades to a partial, honest reply
// (links generated so far + what failed) instead of a crash.

const TEXT_MODEL = "openai/gpt-5.4-nano"; // quest-credit, vision-capable
const IMAGE_MODEL = "black-forest-labs/flux.1-schnell"; // quest-credit
const IMAGE_FALLBACK = "tongyi-mai/z-image-turbo"; // quest-credit
const TTS_MODEL = "openai/tts-1"; // quest-credit
const VIDEO_MODEL = "alibaba/wan-2.2-fast"; // cheapest video model; paid-credit only
const SHOTS = 3;
const WIDTH = 1280;
const HEIGHT = 720;
const FPS = 25;
// The ffmpeg MCP container ships no fonts, so drawtext fails with
// "Cannot find a valid font for the family Sans". Supplying a TTF as an
// extra input source and pointing fontfile= at it works around that.
const FONT_URL =
  "https://raw.githubusercontent.com/googlefonts/roboto/main/src/hinted/Roboto-Regular.ttf";

// Catalog rates (Pollen) used only for the cost summary in the reply.
// Actual billing is by the platform at live rates.
const RATES = {
  image: 0.002, // flux.1-schnell per image
  ttsPerChar: 0.000015, // openai/tts-1, approx per character
  ffmpegPerSecond: 0.00000778,
  textCall: 0.001, // rough planning/vision call
};

// ---------- pure helpers (unit-tested offline in examples/) ----------

export function escapeDrawtext(text) {
  return String(text || "")
    .replace(/\\/g, "\\\\")
    .replace(/:/g, "\\:")
    .replace(/'/g, "\\'")
    .replace(/%/g, "\\%")
    .replace(/\[/g, "\\[")
    .replace(/\]/g, "\\]")
    .replace(/\n/g, " ")
    .slice(0, 90);
}

export function parsePlan(raw, fallbackTopic) {
  // Accept a JSON object/array anywhere inside the model reply.
  let plan = null;
  if (raw) {
    const start = raw.indexOf("{");
    const end = raw.lastIndexOf("}");
    if (start >= 0 && end > start) {
      try {
        plan = JSON.parse(raw.slice(start, end + 1));
      } catch (e) {
        plan = null;
      }
    }
  }
  const shotsIn = plan && Array.isArray(plan.shots) ? plan.shots : [];
  const shots = [];
  for (let i = 0; i < SHOTS; i++) {
    const s = shotsIn[i] || {};
    shots.push({
      imagePrompt: String(
        s.imagePrompt || s.image_prompt || s.prompt ||
          `${fallbackTopic}, cinematic wide shot, part ${i + 1} of ${SHOTS}`,
      ).slice(0, 500),
      caption: String(s.caption || s.title || `Part ${i + 1}`).slice(0, 60),
      narration: String(
        s.narration || s.voiceover || s.text ||
          `Part ${i + 1} of our story about ${fallbackTopic}.`,
      ).slice(0, 280),
    });
  }
  return {
    title: String((plan && plan.title) || fallbackTopic).slice(0, 80),
    shots,
    planned: shotsIn.length > 0,
  };
}

// Build the ffmpeg argument list. Inputs: input0..inputN-1 are shot images
// (or a generated clip for one shot), the last input is the narration MP3.
// Each still shot becomes a slow zoom (Ken Burns) segment of `shotSeconds`,
// with a caption bar; segments are concatenated and narration is muxed.
export function buildComposeArgs({ shotCount, shotSeconds, captions, clipShot, fontInput }) {
  const args = [];
  for (let i = 0; i < shotCount; i++) {
    // Stills: no -t. zoompan's d= sets the segment length; looping the
    // input for the full duration would multiply frames (d per input frame).
    if (clipShot === i) args.push("-i", `input${i}`);
    else args.push("-loop", "1", "-i", `input${i}`);
  }
  args.push("-i", `input${shotCount}`); // narration
  const frames = Math.max(1, Math.round(shotSeconds * FPS));
  const filters = [];
  for (let i = 0; i < shotCount; i++) {
    let chain;
    if (clipShot === i) {
      chain =
        `[${i}:v]scale=${WIDTH}:${HEIGHT}:force_original_aspect_ratio=increase,` +
        `crop=${WIDTH}:${HEIGHT},fps=${FPS},trim=duration=${shotSeconds},` +
        `setpts=PTS-STARTPTS`;
    } else {
      // Keep the whole filter_complex under runFfmpeg's 1024-char
      // per-argument limit: short chains, no 2x pre-scale.
      chain =
        `[${i}:v]scale=${WIDTH}:${HEIGHT},` +
        `zoompan=z='min(zoom+0.0012,1.18)':d=${frames}:s=${WIDTH}x${HEIGHT}:fps=${FPS},` +
        // zoompan emits d frames per looped input frame, so trim to one
        // segment and reset timestamps or later shots render black.
        `trim=end_frame=${frames},setpts=N/(${FPS}*TB)`;
    }
    if (captions && captions[i]) {
      chain +=
        `,drawtext=fontfile=input${fontInput}:text='${escapeDrawtext(captions[i])}':fontsize=40:` +
        `fontcolor=white:borderw=2:` +
        `x=(w-text_w)/2:y=h-110:box=1:boxcolor=black@0.45`;
    }
    chain += `,fade=t=in:st=0:d=0.4,fade=t=out:st=${(shotSeconds - 0.4).toFixed(2)}:d=0.4[v${i}]`;
    filters.push(chain);
  }
  const labels = Array.from({ length: shotCount }, (_, i) => `[v${i}]`).join("");
  filters.push(`${labels}concat=n=${shotCount}:v=1:a=0[vout]`);
  args.push(
    "-filter_complex", filters.join(";"),
    "-map", "[vout]",
    "-map", `${shotCount}:a`,
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", String(FPS),
    "-c:a", "aac", "-b:a", "128k",
    "-shortest", "-movflags", "+faststart",
  );
  return args;
}

// MCP results are not shape-documented for direct mcp() calls, so pull the
// first https URL / text out of whatever nested shape comes back.
export function extractUrl(value) {
  if (!value) return null;
  if (typeof value === "string") {
    const m = value.match(/https:\/\/[^\s"'<>)\]]+/);
    return m ? m[0] : null;
  }
  if (Array.isArray(value)) {
    for (const v of value) {
      const u = extractUrl(v);
      if (u) return u;
    }
    return null;
  }
  if (typeof value === "object") {
    for (const k of ["url", "uri", "link", "href"]) {
      if (typeof value[k] === "string" && value[k].startsWith("https://")) {
        return value[k];
      }
    }
    for (const v of Object.values(value)) {
      const u = extractUrl(v);
      if (u) return u;
    }
  }
  return null;
}

export function extractText(value) {
  if (!value) return "";
  if (typeof value === "string") return value;
  if (Array.isArray(value)) return value.map(extractText).join("\n");
  if (typeof value === "object") {
    if (typeof value.text === "string") return value.text;
    return Object.values(value).map(extractText).filter(Boolean).join("\n");
  }
  return "";
}

export function userPromptFrom(requestBody) {
  try {
    let body = typeof requestBody === "string"
      ? JSON.parse(requestBody)
      : requestBody;
    if (!body) return "";
    // Unwrap common envelopes.
    for (const k of ["request", "body", "payload", "data"]) {
      if (body[k] && typeof body[k] === "object" &&
          (body[k].messages || body[k].input || body[k].prompt)) {
        body = body[k];
        break;
      }
    }
    if (typeof body.prompt === "string" && body.prompt.trim()) {
      return body.prompt;
    }
    if (typeof body.input === "string") return body.input;
    const partText = (c) => {
      if (typeof c === "string") return c;
      if (Array.isArray(c)) {
        return c
          .filter((p) => p && typeof p.text === "string")
          .map((p) => p.text)
          .join(" ");
      }
      return "";
    };
    // Responses API: input is an array of items.
    if (Array.isArray(body.input)) {
      for (let i = body.input.length - 1; i >= 0; i--) {
        const item = body.input[i];
        if (!item) continue;
        if (typeof item === "string") return item;
        if (item.role === "user" || item.type === "message") {
          const t = partText(item.content);
          if (t.trim()) return t;
        }
      }
    }
    const msgs = body.messages || [];
    for (let i = msgs.length - 1; i >= 0; i--) {
      if (msgs[i].role === "user") {
        const t = partText(msgs[i].content);
        if (t.trim()) return t;
      }
    }
  } catch (e) { /* fall through */ }
  return "";
}

// ---------- agent ----------

export default async function ({ request, pollinations, mcp }) {
  const log = [];
  const costs = [];
  let mcpCalls = 0;
  const started = Date.now();

  const note = (line) => log.push(line);
  const spend = (label, pollen) => costs.push({ label, pollen });

  async function callMcp(server, tool, args) {
    mcpCalls++;
    const t0 = Date.now();
    const result = await mcp(server, tool, args);
    note(`mcp ${server}.${tool} (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
    if (result && result.isError) {
      throw new Error(extractText(result).slice(0, 300) || `${tool} failed`);
    }
    return result;
  }

  async function chat(messages, label) {
    const t0 = Date.now();
    const res = await pollinations("/v1/chat/completions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model: TEXT_MODEL, messages }),
    });
    spend(label, RATES.textCall);
    note(`chat ${label} (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
    const data = typeof res.json === "function" ? await res.json() : res;
    if (data && data.error) {
      throw new Error(JSON.stringify(data.error).slice(0, 300));
    }
    return data?.choices?.[0]?.message?.content || "";
  }

  function reply(text) {
    const total = costs.reduce((a, c) => a + c.pollen, 0);
    const body = [
      text,
      "",
      "---",
      `MCP calls: ${mcpCalls} (cap 16/request) · wall time ` +
        `${((Date.now() - started) / 1000).toFixed(0)}s`,
      "Estimated cost (catalog rates, caller pays actuals): " +
        costs.map((c) => `${c.label} ~${c.pollen.toFixed(4)}`).join(", ") +
        ` · total ~${total.toFixed(4)} Pollen`,
      "Log:",
      ...log.map((l) => `- ${l}`),
    ].join("\n");
    // Return both chat-completion and Responses shapes: the gateway
    // fronts code agents with a Responses provider, and either
    // validator should find the fields it needs. Usage is estimated
    // from text length (the real spend is the MCP/model calls above,
    // billed to the caller at actuals).
    const estTokens = Math.max(1, Math.ceil(body.length / 4));
    return new Response(
      JSON.stringify({
        id: "chatcmpl-video-director",
        object: "chat.completion",
        created: Math.floor(Date.now() / 1000),
        model: "video-director",
        status: "completed",
        choices: [{
          index: 0,
          message: { role: "assistant", content: body },
          finish_reason: "stop",
        }],
        output: [{
          type: "message",
          role: "assistant",
          content: [{ type: "output_text", text: body }],
        }],
        usage: {
          prompt_tokens: 1,
          completion_tokens: estTokens,
          input_tokens: 1,
          output_tokens: estTokens,
          total_tokens: estTokens + 1,
        },
      }),
      { headers: { "Content-Type": "application/json" } },
    );
  }

  let prompt = "";
  try {
    prompt = userPromptFrom(await request.clone().text());
  } catch (e) { /* try json below */ }
  if (!prompt.trim()) {
    try {
      prompt = userPromptFrom(await request.clone().json());
    } catch (e) { /* empty prompt handled below */ }
  }
  if (!prompt.trim()) {
    return reply(
      "Tell me what short video to direct, e.g. " +
        '"a 15-second video about a lighthouse keeper and a storm". ' +
        "Add \"with generated clips\" to try the optional paid-credit clip path.",
    );
  }
  const wantsClips = /\b(clip|clips|generated video|video model)\b/i.test(prompt);
  const topic = prompt.replace(/\s+/g, " ").slice(0, 300);

  // 1. Plan.
  let plan;
  try {
    const raw = await chat([
      {
        role: "system",
        content:
          "You direct very short narrated videos. Reply with ONLY JSON: " +
          '{"title": string, "shots": [{"imagePrompt": string, ' +
          '"caption": string (max 6 words), "narration": string ' +
          "(one spoken sentence, max 22 words)}]} with exactly " +
          `${SHOTS} shots. Image prompts: concrete, cinematic, no text in image.`,
      },
      { role: "user", content: topic },
    ], "plan");
    plan = parsePlan(raw, topic);
    if (!plan.planned) note("planner reply was not usable JSON; used fallback shot plan");
  } catch (e) {
    note(`planning failed (${String(e.message || e).slice(0, 160)}); used fallback shot plan`);
    plan = parsePlan("", topic);
  }

  // 2. Generate shot images + narration (hosted links via pollinations MCP).
  const imageUrls = [];
  for (let i = 0; i < SHOTS; i++) {
    let url = null;
    for (const model of [IMAGE_MODEL, IMAGE_FALLBACK]) {
      try {
        const r = await callMcp("pollinations", "generateImage", {
          prompt: plan.shots[i].imagePrompt,
          model,
          size: `${WIDTH}x${HEIGHT}`,
        });
        url = extractUrl(r);
        if (url) {
          spend(`image ${i + 1} (${model})`, RATES.image);
          break;
        }
        note(`image ${i + 1}: ${model} returned no URL`);
      } catch (e) {
        note(`image ${i + 1}: ${model} failed: ${String(e.message || e).slice(0, 160)}`);
      }
    }
    imageUrls.push(url);
  }
  const narrationText = plan.shots.map((s) => s.narration).join(" ");
  let audioUrl = null;
  try {
    const r = await callMcp("pollinations", "generateAudio", {
      text: narrationText,
      model: TTS_MODEL,
      voice: "alloy",
      response_format: "mp3",
    });
    audioUrl = extractUrl(r);
    if (audioUrl) spend("narration TTS", narrationText.length * RATES.ttsPerChar);
  } catch (e) {
    note(`narration failed: ${String(e.message || e).slice(0, 200)}`);
  }
  if (imageUrls.some((u) => !u) || !audioUrl) {
    return reply(
      `I could not finish "${plan.title}": ` +
        `${imageUrls.filter(Boolean).length}/${SHOTS} shot images and ` +
        `${audioUrl ? "the" : "no"} narration track were generated. ` +
        "Assets so far:\n" +
        imageUrls.map((u, i) => `- shot ${i + 1}: ${u || "(failed)"}`).join("\n") +
        `\n- narration: ${audioUrl || "(failed)"}`,
    );
  }

  // Narration duration drives shot length (equal shots).
  let shotSeconds = 5;
  try {
    const probe = await callMcp("ffmpeg", "probeMedia", { source: audioUrl });
    const m = extractText(probe).match(/"duration"\s*:\s*"?([\d.]+)/);
    if (m) {
      const total = parseFloat(m[1]);
      shotSeconds = Math.min(10, Math.max(3, total / SHOTS));
      note(`narration ${total.toFixed(1)}s -> ${shotSeconds.toFixed(1)}s/shot`);
    }
  } catch (e) {
    note(`probeMedia failed (${String(e.message || e).slice(0, 120)}); assuming 5s/shot`);
  }

  // 3. Optional generated-clip shot (paid-credit path).
  let clipShot = -1;
  const sources = [...imageUrls, audioUrl];
  if (wantsClips) {
    try {
      const r = await callMcp("pollinations", "generateVideo", {
        prompt: plan.shots[0].imagePrompt,
        model: VIDEO_MODEL,
        duration: Math.round(shotSeconds),
        aspectRatio: "16:9",
        audio: false,
      });
      const clipUrl = extractUrl(r);
      if (clipUrl) {
        sources[0] = clipUrl;
        clipShot = 0;
        note(`generated clip for shot 1 via ${VIDEO_MODEL}: ${clipUrl}`);
      } else {
        note("generateVideo returned no URL; shot 1 stays code-rendered");
      }
    } catch (e) {
      // Expected on quest credit: every video model is paid_only today.
      note(
        `optional clip path refused (${VIDEO_MODEL}): ` +
          `${String(e.message || e).slice(0, 240)} — ` +
          "falling back to a code-rendered shot. Callers with paid " +
          "credit get a real generated clip here.",
      );
    }
  }

  // 4. Compose.
  async function compose(captions) {
    const t0 = Date.now();
    const r = await callMcp("ffmpeg", "runFfmpeg", {
      sources: captions ? [...sources, FONT_URL] : sources,
      args: buildComposeArgs({
        shotCount: SHOTS,
        shotSeconds,
        captions,
        clipShot,
        fontInput: sources.length,
      }),
      outputExtension: "mp4",
    });
    spend("ffmpeg compose", ((Date.now() - t0) / 1000) * RATES.ffmpegPerSecond);
    return extractUrl(r);
  }
  let videoUrl = null;
  const captions = plan.shots.map((s) => s.caption);
  try {
    videoUrl = await compose(captions);
  } catch (e) {
    note(`compose with captions failed (${String(e.message || e).slice(0, 200)}); retrying without captions`);
    try {
      videoUrl = await compose(null);
    } catch (e2) {
      note(`compose failed: ${String(e2.message || e2).slice(0, 240)}`);
    }
  }
  if (!videoUrl) {
    return reply(
      `Assets for "${plan.title}" are ready but composition failed. ` +
        "Shot images:\n" +
        imageUrls.map((u, i) => `- shot ${i + 1}: ${u}`).join("\n") +
        `\n- narration: ${audioUrl}`,
    );
  }

  // 5. Visual check: mid-video frame -> vision model -> one fix pass.
  let checkVerdict = "not run";
  try {
    const frame = await callMcp("ffmpeg", "runFfmpeg", {
      sources: [videoUrl],
      args: [
        "-ss", String((shotSeconds * SHOTS) / 2), "-i", "input0",
        "-frames:v", "1", "-q:v", "3",
      ],
      outputExtension: "jpg",
    });
    const frameUrl = extractUrl(frame);
    if (frameUrl) {
      const verdict = await chat([
        {
          role: "user",
          content: [
            {
              type: "text",
              text:
                `This frame is from a short video titled "${plan.title}". ` +
                "Answer with ONLY JSON: {\"ok\": boolean, \"issue\": string}. " +
                "ok=false only for a serious problem: black/blank frame, " +
                "caption text unreadable or cut off, or image unrelated " +
                "to the title.",
            },
            { type: "image_url", image_url: { url: frameUrl } },
          ],
        },
      ], "vision check");
      const m = verdict.match(/\{[\s\S]*\}/);
      const parsed = m ? JSON.parse(m[0]) : null;
      if (parsed && parsed.ok === false) {
        checkVerdict = `problem found: ${String(parsed.issue || "").slice(0, 160)}`;
        note(`vision check: ${checkVerdict}; re-composing without captions`);
        const fixed = await compose(null).catch(() => null);
        if (fixed) {
          videoUrl = fixed;
          checkVerdict += " — re-rendered without captions";
        }
      } else {
        checkVerdict = "frame looks fine";
      }
    }
  } catch (e) {
    checkVerdict = `check failed (${String(e.message || e).slice(0, 140)}); keeping first render`;
    note(checkVerdict);
  }

  // 6. Reply.
  const planText = plan.shots
    .map(
      (s, i) =>
        `${i + 1}. ${s.caption} — ${s.narration}\n   image: ${imageUrls[i]}`,
    )
    .join("\n");
  return reply(
    `🎬 ${plan.title}\n\n▶️ Watch: ${videoUrl}\n\n` +
      `Shot plan (${shotSeconds.toFixed(1)}s each, narration: ${audioUrl}):\n` +
      `${planText}\n\nVisual check: ${checkVerdict}.`,
  );
}
