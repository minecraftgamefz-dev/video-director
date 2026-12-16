#!/usr/bin/env python3
"""Video director: prompt -> finished MP4, by writing code.

Pipeline: plan shots with a text model -> generate image + narration
assets -> render each shot with generated code (ffmpeg filter graphs,
Manim/PIL diagram) -> assemble with transitions -> extract frames and
have a vision model critique them -> fix caption problems and
re-render -> deliver with a full run log and cost ledger.

Default path runs entirely on quest credit. The optional clip shot
tries the cheapest model-generated video clip; every video model is
currently paid_only, so on quest credit the platform refuses, the
refusal is logged verbatim, and the shot falls back to a code-rendered
animated clip. With paid credit the same path returns a real clip.

Usage:
  python3 director.py "Why the Moon changes shape" --out examples/moon \
      --try-clip --manim-python .venv-manim/bin/python
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from compositor import DRAFT_STYLE, FIXED_STYLE, build_render_script
from ledger import PRICING, Ledger, text_cost
from manim_diagram import build_scene_source
from plan import plan_messages, extract_json, validate_plan, resolve_clip_shot
from pollinations_client import (
    IMAGE_MODEL, TEXT_MODEL, TTS_MODEL, VIDEO_MODEL, VISION_MODEL,
    Client, PollinationsError,
)
import visual_check


class RunLog:
    def __init__(self, path, title, append=False):
        self.path = path
        if append and os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                self.lines = fh.read().rstrip("\n").split("\n")
            self.lines += ["", "---", "", "## Resumed run", ""]
        else:
            self.lines = ["# Run log - %s" % title, ""]
        self.flush()

    def log(self, message):
        stamp = time.strftime("%H:%M:%S")
        line = "- [%s] %s" % (stamp, message)
        print(line, flush=True)
        self.lines.append(line)
        self.flush()

    def section(self, title):
        self.lines += ["", "## %s" % title, ""]
        print("\n## %s" % title, flush=True)
        self.flush()

    def block(self, text):
        self.lines += ["", "```", text.rstrip(), "```", ""]
        print(text, flush=True)
        self.flush()

    def flush(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(self.lines) + "\n")


def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "json", path],
        capture_output=True, text=True, check=True)
    return float(json.loads(out.stdout)["format"]["duration"])


def probe_video_stream_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=duration", "-of", "json", path],
        capture_output=True, text=True, check=True)
    streams = json.loads(out.stdout).get("streams") or []
    return float(streams[0]["duration"]) if streams else 0.0


def guard_paid(error, context):
    """Stop the run if a non-clip call hits a paid-balance wall."""
    text = str(error).lower()
    if any(s in text for s in ("paid", "insufficient_balance",
                                "payment_required", "402")):
        raise SystemExit(
            "STOP: %s hit a balance/paid wall outside the deliberate "
            "clip attempt: %s" % (context, error))


def make_plan(client, ledger, log, prompt, n_shots, try_clip):
    messages = plan_messages(prompt, n_shots=n_shots, try_clip=try_clip)
    last_error = None
    for attempt in (1, 2):
        try:
            content, usage, model = client.chat(
                messages, model=TEXT_MODEL, temperature=0.7, max_tokens=1800)
        except PollinationsError as exc:
            guard_paid(exc, "plan")
            raise
        cost = text_cost(TEXT_MODEL, usage)
        ledger.add("plan", model, "shot plan attempt %d" % attempt,
                   cost, usage=usage)
        log.log("plan call attempt %d: %s usage=%s cost=%.6f Pollen"
                % (attempt, model, usage, cost))
        try:
            plan = validate_plan(extract_json(content),
                                 n_shots=n_shots, try_clip=try_clip)
            return plan
        except (ValueError, json.JSONDecodeError) as exc:
            last_error = exc
            log.log("plan attempt %d invalid: %s - asking model to fix"
                    % (attempt, exc))
            messages = messages + [
                {"role": "assistant", "content": content},
                {"role": "user",
                 "content": "That plan was invalid: %s. Reply with ONLY "
                            "the corrected JSON object." % exc},
            ]
    raise SystemExit("plan failed validation twice: %s" % last_error)


def generate_assets(client, ledger, log, plan, out_dir, voice, seed_base):
    assets = os.path.join(out_dir, "assets")
    os.makedirs(assets, exist_ok=True)
    for shot in plan["shots"]:
        i = shot["index"]
        img_path = os.path.join(assets, "image_%d.jpg" % i)
        if not os.path.exists(img_path):
            try:
                body, ctype = client.image(
                    shot["image_prompt"], model=IMAGE_MODEL,
                    width=1280, height=720, seed=seed_base + i)
            except PollinationsError as exc:
                guard_paid(exc, "image shot %d" % i)
                raise
            with open(img_path, "wb") as fh:
                fh.write(body)
            cost = PRICING[IMAGE_MODEL]["per_image"]
            ledger.add("image", IMAGE_MODEL,
                       "shot %d image: %s" % (i, shot["image_prompt"][:60]),
                       cost)
            log.log("shot %d image: %d bytes (%s) cost=%.6f Pollen"
                    % (i, len(body), ctype, cost))
        audio_path = os.path.join(assets, "narration_%d.mp3" % i)
        if not os.path.exists(audio_path):
            try:
                body = client.speech(shot["narration"], model=TTS_MODEL,
                                     voice=voice)
            except PollinationsError as exc:
                guard_paid(exc, "tts shot %d" % i)
                raise
            with open(audio_path, "wb") as fh:
                fh.write(body)
            cost = len(shot["narration"]) * PRICING[TTS_MODEL]["per_char"]
            ledger.add("tts", TTS_MODEL,
                       "shot %d narration (%d chars)" % (i, len(shot["narration"])),
                       cost)
            log.log("shot %d narration: %d bytes cost=%.6f Pollen"
                    % (i, len(body), cost))
        audio_dur = probe_duration(audio_path)
        shot["audio_duration"] = round(audio_dur, 3)
        shot["duration"] = round(audio_dur + 0.9, 3)
        log.log("shot %d (%s) narration %.2fs -> shot %.2fs"
                % (i, shot["shot_type"], audio_dur, shot["duration"]))


def try_clip(client, ledger, log, plan, out_dir):
    """One attempt at a model-generated clip; fall back on refusal."""
    for shot in plan["shots"]:
        if shot["shot_type"] != "clip":
            shot.setdefault("render_as", shot["shot_type"])
            continue
        log.section("Optional clips path (shot %d)" % shot["index"])
        log.log("attempting model-generated clip: model=%s duration=5s "
                "prompt=%r" % (VIDEO_MODEL, shot["image_prompt"]))
        try:
            body = client.video_clip(shot["image_prompt"],
                                     model=VIDEO_MODEL, duration=5)
        except PollinationsError as exc:
            refusal = "HTTP %s: %s" % (exc.status, exc.body_text.strip())
            log.log("clip request refused by platform (verbatim):")
            log.block(refusal)
            ledger.add("clip_attempt", VIDEO_MODEL,
                       "shot %d clip attempt - refused, not charged"
                       % shot["index"], 0.0,
                       note="paid_only model; quest-credit balance cannot "
                            "pay for video generation")
            resolved = resolve_clip_shot(shot, refusal)
            shot.update(resolved)
            log.log("falling back to code-rendered animated clip for "
                    "shot %d (stronger-motion animated still; NOT a "
                    "model-generated clip)" % shot["index"])
            continue
        path = os.path.join(out_dir, "assets", "clip_%d.mp4" % shot["index"])
        with open(path, "wb") as fh:
            fh.write(body)
        cost = 5 * PRICING[VIDEO_MODEL]["per_video_second"]
        ledger.add("clip", VIDEO_MODEL, "shot %d generated clip 5s"
                   % shot["index"], cost)
        shot.update(resolve_clip_shot(shot, None))
        log.log("clip generated: %d bytes cost=%.6f Pollen" % (len(body), cost))


def render_diagram_manim(log, plan, out_dir, manim_python):
    """Pre-render the diagram shot with Manim if available."""
    for shot in plan["shots"]:
        if shot["shot_type"] != "diagram":
            continue
        existing = os.path.join(out_dir, "assets", "diagram.mp4")
        if shot.get("diagram_video") and os.path.exists(existing):
            log.log("diagram already rendered (%s), reusing" % existing)
            return
        scene_src = build_scene_source(shot["diagram"], shot["duration"])
        scene_path = os.path.join(out_dir, "generated", "diagram_scene.py")
        with open(scene_path, "w", encoding="utf-8") as fh:
            fh.write(scene_src)
        log.log("diagram scene written to generated/diagram_scene.py "
                "(kind=%s)" % shot["diagram"]["kind"])
        if not manim_python:
            log.log("no Manim python configured - PIL diagram animation "
                    "will render inside the generated render script")
            return
        media_dir = os.path.join(out_dir, "assets", "manim")
        cmd = [manim_python, "-m", "manim", "render", "-qm",
               "--format=mp4", "--media_dir", media_dir,
               scene_path, "DiagramScene"]
        log.log("rendering diagram with Manim: %s" % " ".join(cmd))
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=900)
        produced = None
        for root, _dirs, files in os.walk(media_dir):
            for name in files:
                if name == "DiagramScene.mp4":
                    produced = os.path.join(root, name)
        if proc.returncode == 0 and produced:
            dest = os.path.join(out_dir, "assets", "diagram.mp4")
            shutil.copyfile(produced, dest)
            shot["diagram_video"] = "assets/diagram.mp4"
            log.log("Manim diagram rendered: %s (%.2fs)"
                    % (dest, probe_duration(dest)))
        else:
            log.log("Manim render failed (rc=%s); falling back to PIL "
                    "diagram animation. stderr tail:" % proc.returncode)
            log.block((proc.stderr or proc.stdout)[-1500:])


def render_pass(log, plan, out_dir, style, output_name):
    script = build_render_script(plan, style, output_name)
    script_path = os.path.join(
        out_dir, "generated", "render_%s.py" % style["name"])
    with open(script_path, "w", encoding="utf-8") as fh:
        fh.write(script)
    log.log("generated render code: generated/render_%s.py -> %s"
            % (style["name"], output_name))
    proc = subprocess.run([sys.executable, script_path],
                          capture_output=True, text=True, timeout=1800)
    log.block(proc.stdout[-3000:] + (("\nSTDERR:\n" + proc.stderr[-1500:])
                                     if proc.returncode else ""))
    if proc.returncode != 0:
        raise SystemExit("render pass %s failed" % style["name"])
    return os.path.join(out_dir, output_name)


def check_pass(client, ledger, log, plan, out_dir, video_path, style, tag):
    starts = visual_check.shot_start_times(plan["shots"])
    frames = visual_check.extract_frames(
        video_path, starts, os.path.join(out_dir, "frames_" + tag))
    log.log("extracted %d frames to frames_%s/" % (len(frames), tag))
    issues = visual_check.local_checks(plan["shots"], style, frames)
    for issue in issues:
        log.log("local check issue: shot %s %s - %s"
                % (issue["shot"], issue["kind"], issue["detail"]))
    if not issues:
        log.log("local checks: no caption-fit or black-frame problems")
    messages = visual_check.vision_messages(plan["shots"], frames)
    try:
        content, usage, model = client.chat(
            messages, model=VISION_MODEL, temperature=0.1, max_tokens=800)
    except PollinationsError as exc:
        guard_paid(exc, "vision check")
        raise
    cost = text_cost(VISION_MODEL, usage)
    ledger.add("vision_check", model, "%s frame critique" % tag, cost,
               usage=usage)
    log.log("vision check (%s): usage=%s cost=%.6f Pollen" % (tag, usage, cost))
    result = visual_check.parse_vision_reply(content)
    log.log("vision verdict: %s" % result["verdict"])
    log.block(content.strip())
    return issues + result["issues"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt")
    parser.add_argument("--out", required=True)
    parser.add_argument("--shots", type=int, default=6)
    parser.add_argument("--try-clip", action="store_true",
                        help="include one clip shot and attempt the "
                             "optional model-generated clip path")
    parser.add_argument("--voice", default="nova")
    parser.add_argument("--seed-base", type=int, default=22497)
    parser.add_argument("--resume", action="store_true",
                        help="reuse plan.json + costs_partial.json and "
                             "existing assets in --out (after a crash)")
    parser.add_argument("--manim-python", default=None,
                        help="python executable with manim installed")
    args = parser.parse_args(argv)

    out_dir = os.path.abspath(args.out)
    os.makedirs(os.path.join(out_dir, "generated"), exist_ok=True)
    with open(os.path.join(out_dir, "prompt.txt"), "w", encoding="utf-8") as fh:
        fh.write(args.prompt + "\n")
    log = RunLog(os.path.join(out_dir, "run_log.md"), args.prompt,
                 append=args.resume)
    log.log("prompt: %s" % args.prompt)
    log.log("models: plan/vision=%s image=%s tts=%s clip=%s (optional)"
            % (TEXT_MODEL, IMAGE_MODEL, TTS_MODEL, VIDEO_MODEL))
    client = Client()
    ledger = Ledger()
    try:
        balance_before = client.balance()
        log.log("balance before: %s" % json.dumps(balance_before))
    except Exception as exc:  # balance endpoint is flaky; not fatal
        balance_before = None
        log.log("balance before: unavailable (%s)" % exc)

    def save_partial():
        with open(os.path.join(out_dir, "costs_partial.json"), "w",
                  encoding="utf-8") as fh:
            fh.write(ledger.to_json() + "\n")

    plan_path = os.path.join(out_dir, "plan.json")
    partial_path = os.path.join(out_dir, "costs_partial.json")
    if args.resume and os.path.exists(plan_path):
        with open(plan_path, encoding="utf-8") as fh:
            plan = json.load(fh)
        if os.path.exists(partial_path):
            with open(partial_path, encoding="utf-8") as fh:
                ledger.entries = json.load(fh)["entries"]
        log.log("resumed: loaded plan.json and %d ledger entries "
                "(%.6f Pollen already spent)" % (len(ledger.entries),
                                                 ledger.total()))
    else:
        log.section("Plan")
        plan = make_plan(client, ledger, log, args.prompt, args.shots,
                         args.try_clip)
        save_partial()
    log.log("title: %s" % plan["title"])
    for shot in plan["shots"]:
        log.log("shot %d [%s/%s] %s" % (shot["index"], shot["shot_type"],
                                         shot["motion"], shot["narration"]))
    with open(os.path.join(out_dir, "plan.json"), "w", encoding="utf-8") as fh:
        json.dump(plan, fh, indent=2)

    log.section("Assets")
    generate_assets(client, ledger, log, plan, out_dir, args.voice,
                    args.seed_base)
    save_partial()
    if not (args.resume and any(
            e["kind"] in ("clip", "clip_attempt") for e in ledger.entries)):
        try_clip(client, ledger, log, plan, out_dir)
        save_partial()
    else:
        log.log("resumed: clip attempt already in ledger, not retrying")
    render_diagram_manim(log, plan, out_dir, args.manim_python)
    with open(os.path.join(out_dir, "plan.json"), "w", encoding="utf-8") as fh:
        json.dump(plan, fh, indent=2)

    log.section("Draft render + visual check")
    draft_path = render_pass(log, plan, out_dir, DRAFT_STYLE, "video_draft.mp4")
    log.log("draft: %.2fs container / %.2fs video stream, %d bytes"
            % (probe_duration(draft_path),
               probe_video_stream_duration(draft_path),
               os.path.getsize(draft_path)))
    if probe_video_stream_duration(draft_path) < probe_duration(draft_path) - 1.0:
        raise SystemExit("draft video stream is shorter than container - "
                         "a shot rendered without frames")
    issues = check_pass(client, ledger, log, plan, out_dir, draft_path,
                        DRAFT_STYLE, "draft")
    save_partial()
    needs_fix, reason = visual_check.decide_fix(issues)
    log.log("fix decision: %s" % reason)

    log.section("Final render")
    if needs_fix:
        final_path = render_pass(log, plan, out_dir, FIXED_STYLE, "video.mp4")
        log.log("final: %.2fs, %d bytes"
                % (probe_duration(final_path), os.path.getsize(final_path)))
        log.section("Visual check of final render")
        final_issues = check_pass(client, ledger, log, plan, out_dir,
                                  final_path, FIXED_STYLE, "final")
        save_partial()
        remaining = [i for i in final_issues
                     if i["kind"] in visual_check.FIXABLE_KINDS]
        if remaining:
            log.log("WARNING: caption issues remain after fix: %s" % remaining)
        else:
            log.log("caption issues resolved in final render; remaining "
                    "vision notes (if any) are in the critique above")
    else:
        final_path = os.path.join(out_dir, "video.mp4")
        shutil.copyfile(draft_path, final_path)
        log.log("draft passed the check; delivered as video.mp4")

    log.section("Costs")
    with open(os.path.join(out_dir, "costs.json"), "w", encoding="utf-8") as fh:
        fh.write(ledger.to_json() + "\n")
    with open(os.path.join(out_dir, "costs.md"), "w", encoding="utf-8") as fh:
        fh.write("# Cost breakdown - %s\n\n%s\n\nTotal: **%.6f Pollen** "
                 "(quest credit; no paid balance used)\n"
                 % (plan["title"], ledger.markdown_table(), ledger.total()))
    log.block(ledger.markdown_table())
    log.log("TOTAL COST: %.6f Pollen" % ledger.total())
    try:
        log.log("balance after: %s" % json.dumps(client.balance()))
    except Exception as exc:
        log.log("balance after: unavailable (%s)" % exc)
    log.log("delivered: %s (%.2fs, %.1f MB)"
            % (final_path, probe_duration(final_path),
               os.path.getsize(final_path) / 1e6))
    print(json.dumps({"title": plan["title"], "video": final_path,
                      "duration": probe_duration(final_path),
                      "total_pollen": ledger.total()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
