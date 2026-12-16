"""Generated render script - video director run.

Title: How Sourdough Rises: Wild Yeast, Patience, and a Very Hot Oven
Caption style: fixed
Re-run with: python3 render_fixed.py  (assets must sit in ../assets/)
"""

CONFIG_JSON = '{\n "title": "How Sourdough Rises: Wild\\nYeast, Patience, and a\\nVery Hot Oven",\n "style": {\n  "name": "fixed",\n  "caption_fontsize": 30,\n  "caption_wrap_chars": 54,\n  "caption_box": true,\n  "caption_y_offset": 96,\n  "title_fontsize": 52\n },\n "shots": [\n  {\n   "index": 1,\n   "narration": "Watch how a sourdough loaf rises: tiny wild yeast and bacteria feast, releasing gas that stretches the dough.",\n   "image_prompt": "Cinematic 16:9 still image of a glass bowl with a bubbling sourdough starter, flour-dusted rim, soft warm window light, visible gas bubbles rising through glossy dough, shallow depth of field, realistic texture, no text, no words, no logos, high detail, filmic contrast",\n   "shot_type": "title",\n   "motion": "zoom_in",\n   "diagram": null,\n   "audio_duration": 6.936,\n   "duration": 7.836,\n   "render_as": "title",\n   "caption_text": "Watch how a sourdough loaf rises: tiny wild yeast and\\nbacteria feast, releasing gas that stretches the dough."\n  },\n  {\n   "index": 2,\n   "narration": "During fermentation, the yeast creates carbon dioxide, while acids strengthen gluten so the loaf can hold expanding bubbles.",\n   "image_prompt": "Cinematic 16:9 still image of a wooden workbench with a folded ball of dough under a linen cloth, faint steam, a few flour specks in the air, side lighting emphasizing elasticity, natural colors, realistic dough surface tension, no text or words, no watermark, high detail",\n   "shot_type": "image",\n   "motion": "pan_right",\n   "diagram": null,\n   "audio_duration": 7.944,\n   "duration": 8.844,\n   "render_as": "image",\n   "caption_text": "During fermentation, the yeast creates carbon dioxide, while\\nacids strengthen gluten so the loaf can hold expanding bubbles."\n  },\n  {\n   "index": 3,\n   "narration": "To picture the key shift: fermentation builds gas, then the oven\\u2019s heat makes the dough expand rapidly and set.",\n   "image_prompt": "Cinematic 16:9 still image of a person gently scoring a risen dough round on a floured surface, tight framing on the dough skin, fine flour dust, dramatic side light, micro-bubbles visible near the surface, no text or words, realistic baking prep atmosphere",\n   "shot_type": "image",\n   "motion": "zoom_in",\n   "diagram": null,\n   "audio_duration": 7.056,\n   "duration": 7.956,\n   "render_as": "image",\n   "caption_text": "To picture the key shift: fermentation builds gas, then\\nthe oven\\u2019s heat makes the dough expand rapidly and set."\n  },\n  {\n   "index": 4,\n   "narration": "In the hot oven, trapped gas inflates the dough until starch gelatinizes and proteins set, locking the airy crumb.",\n   "image_prompt": "Cinematic 16:9 still image of a Dutch oven door opening slightly, bright oven glow, gentle puff of steam, a boule rising inside with pronounced oven spring, golden-brown tones forming, moody contrast, no text, no words, no logos",\n   "shot_type": "image",\n   "motion": "zoom_out",\n   "diagram": null,\n   "audio_duration": 7.2,\n   "duration": 8.1,\n   "render_as": "image",\n   "caption_text": "In the hot oven, trapped gas inflates the dough until\\nstarch gelatinizes and proteins set, locking the airy\\ncrumb."\n  },\n  {\n   "index": 5,\n   "narration": "Think in numbers: feed the starter for 24 hours, bulk rise around 4 to 6, bake near 230\\u00b0C for crust and set.",\n   "image_prompt": "Cinematic 16:9 still image of a kitchen scene: a digital thermometer on the counter beside a cast-iron Dutch oven, a timer display blurred without readable numbers, dough bench, warm tungsten light, realistic utensils, no text or words, no logos, shallow depth of field",\n   "shot_type": "diagram",\n   "motion": "pan_left",\n   "diagram": {\n    "kind": "bars",\n    "title": "Typical sourdough timeline and temperatures",\n    "items": [\n     {\n      "label": "Starter feed (hours)",\n      "value": 24.0\n     },\n     {\n      "label": "Bulk fermentation (hours)",\n      "value": 5.0\n     },\n     {\n      "label": "Oven temp (\\u00b0C)",\n      "value": 230.0\n     },\n     {\n      "label": "Bake time (minutes)",\n      "value": 35.0\n     }\n    ]\n   },\n   "audio_duration": 8.232,\n   "duration": 9.132,\n   "render_as": "diagram",\n   "diagram_video": "assets/diagram.mp4",\n   "caption_text": "Think in numbers: feed the starter for 24 hours, bulk\\nrise around 4 to 6, bake near 230\\u00b0C for crust and set."\n  },\n  {\n   "index": 6,\n   "narration": "That rise is teamwork: patience to grow gas, shaping to keep structure, and heat that seals it into a final, airy loaf.",\n   "image_prompt": "Cinematic 16:9 still image of a freshly baked sourdough loaf cooling on a wire rack, steam fading, crust crackling texture, sliced cross-section showing open crumb, warm diffused backlight, rustic kitchen background, no text or words, high realism",\n   "shot_type": "image",\n   "motion": "zoom_in",\n   "diagram": null,\n   "audio_duration": 7.344,\n   "duration": 8.244,\n   "render_as": "image",\n   "caption_text": "That rise is teamwork: patience to grow gas, shaping to keep\\nstructure, and heat that seals it into a final, airy loaf."\n  }\n ],\n "output": "video.mp4",\n "font": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"\n}'

import json
import math
import os
import subprocess
import sys

CONFIG = json.loads(CONFIG_JSON)
FONT = CONFIG["font"]
W, H, FPS = 1280, 720, 30
RUN_DIR = os.path.dirname(os.path.abspath(__file__))
# render script lives in <run>/generated/, assets in <run>/assets/
BASE = os.path.dirname(RUN_DIR)


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def esc(path):
    return path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def caption_filter(shot, style):
    cap_file = os.path.join(BASE, "assets", "caption_%d.txt" % shot["index"])
    with open(cap_file, "w", encoding="utf-8") as fh:
        fh.write(shot["caption_text"])
    parts = [
        "drawtext=fontfile='%s'" % esc(FONT),
        "textfile='%s'" % esc(cap_file),
        "fontsize=%d" % style["caption_fontsize"],
        "fontcolor=white",
        "borderw=2",
        "bordercolor=black@0.65",
        "line_spacing=6",
        "expansion=none",
        "x=(w-text_w)/2",
        "y=h-%d-text_h" % style["caption_y_offset"],
    ]
    if style.get("caption_box"):
        parts += ["box=1", "boxcolor=black@0.68", "boxborderw=14"]
    return ":".join(parts)


def title_filter(shot, style):
    title_file = os.path.join(BASE, "assets", "title.txt")
    with open(title_file, "w", encoding="utf-8") as fh:
        fh.write(CONFIG["title"])
    return ":".join([
        "drawtext=fontfile='%s'" % esc(FONT),
        "textfile='%s'" % esc(title_file),
        "fontsize=%d" % style["title_fontsize"],
        "fontcolor=white",
        "borderw=2",
        "bordercolor=black@0.7",
        "expansion=none",
        "box=1", "boxcolor=black@0.45", "boxborderw=20",
        "x=(w-text_w)/2", "y=(h-text_h)/2-40",
    ])


def motion_filter(shot, dur):
    frames = int(round(dur * FPS))
    motion = shot.get("motion") or "zoom_in"
    render_as = shot.get("render_as") or shot["shot_type"]
    if render_as == "animated_fallback":
        # Stronger move so the fallback still reads as a moving shot:
        # diagonal push-in across the frame.
        return (
            "scale=2560:1440,"
            "zoompan=z='min(1+0.0016*on,1.38)'"
            ":x='(iw-iw/zoom)*(0.15+0.7*on/%d)'"
            ":y='(ih-ih/zoom)*(0.2+0.6*on/%d)'"
            ":d=%d:s=%dx%d:fps=%d" % (frames, frames, frames, W, H, FPS)
        )
    if motion == "zoom_out":
        return (
            "scale=2560:1440,"
            "zoompan=z='max(1.18-0.0008*on,1.0)'"
            ":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            ":d=%d:s=%dx%d:fps=%d" % (frames, W, H, FPS)
        )
    if motion in ("pan_left", "pan_right"):
        direction = "1-t/%.3f" % dur if motion == "pan_left" else "t/%.3f" % dur
        return (
            "scale=1536:864,"
            "crop=%d:%d:x='(in_w-out_w)*(%s)':y='(in_h-out_h)/2',"
            "fps=%d" % (W, H, direction, FPS)
        )
    return (
        "scale=2560:1440,"
        "zoompan=z='min(1+0.0008*on,1.18)'"
        ":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        ":d=%d:s=%dx%d:fps=%d" % (frames, W, H, FPS)
    )


def draw_diagram_frames(shot, dur, out_dir):
    """PIL-animated explainer frames (bars / steps / orbit)."""
    from PIL import Image, ImageDraw, ImageFont

    spec = shot["diagram"]
    os.makedirs(out_dir, exist_ok=True)
    fps = 15
    total = int(dur * fps)
    title_font = ImageFont.truetype(FONT, 44)
    label_font = ImageFont.truetype(FONT, 30)
    small_font = ImageFont.truetype(FONT, 26)
    accent = (255, 176, 66)
    accent2 = (94, 200, 255)
    items = spec["items"]
    for n in range(total):
        t = n / max(total - 1, 1)
        img = Image.new("RGB", (W, H), (16, 22, 38))
        d = ImageDraw.Draw(img)
        for y in range(H):
            shade = int(10 + 26 * y / H)
            d.line([(0, y), (W, y)], fill=(shade // 2, shade, shade + 22))
        d.text((W // 2, 70), spec["title"], font=title_font,
               fill=(245, 248, 255), anchor="mm")
        if spec["kind"] == "bars":
            max_v = max(it["value"] for it in items) or 1
            bw = 150
            gap = (W - 240 - bw * len(items)) // max(len(items) - 1, 1)
            base_y = 468
            for i, it in enumerate(items):
                grow = min(max((t * 1.4 - i * 0.12), 0.0), 1.0)
                grow = 1 - (1 - grow) ** 3
                h = int(300 * (it["value"] / max_v) * grow)
                x = 120 + i * (bw + gap)
                d.rounded_rectangle([x, base_y - h, x + bw, base_y], 10,
                                    fill=accent if i % 2 == 0 else accent2)
                val = it["value"]
                label = ("%g" % val)
                d.text((x + bw // 2, base_y - h - 26), label,
                       font=label_font, fill=(255, 255, 255), anchor="mm")
                label = "\n".join(__import__("textwrap").wrap(it["label"], 14)[:2])
                d.multiline_text((x + bw // 2, base_y + 34), label,
                                 font=small_font, fill=(210, 220, 240),
                                 anchor="mm", align="center")
            d.line([(90, base_y), (W - 90, base_y)], fill=(140, 160, 200), width=3)
        elif spec["kind"] == "steps":
            for i, it in enumerate(items):
                appear = min(max((t * 1.5 - i * 0.22), 0.0), 1.0)
                if appear <= 0:
                    continue
                y = 175 + i * 82
                x = int(170 + 40 * (1 - appear))
                d.ellipse([x, y - 32, x + 64, y + 32], fill=accent)
                d.text((x + 32, y), str(i + 1), font=label_font,
                       fill=(20, 24, 40), anchor="mm")
                d.text((x + 95, y), it["label"], font=label_font,
                       fill=(240, 245, 255), anchor="lm")
        else:  # orbit
            cx, cy, rx, ry = W // 2, 350, 370, 140
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
                      outline=(120, 145, 190), width=3)
            d.ellipse([cx - 95, cy - 95, cx + 95, cy + 95], fill=(70, 140, 230))
            d.text((cx, cy), "Earth", font=small_font,
                   fill=(255, 255, 255), anchor="mm")
            # sunlight from the left
            for k in range(5):
                yy = cy - 120 + k * 60
                d.line([(40, yy), (150, yy)], fill=accent, width=5)
            d.text((95, cy - 175), "sunlight", font=small_font,
                   fill=accent, anchor="mm")
            angle = t * 2 * math.pi
            mx, my = cx - rx * math.cos(angle), cy + ry * math.sin(angle)
            d.ellipse([mx - 34, my - 34, mx + 34, my + 34],
                      fill=(235, 238, 245))
            # shadow side faces away from the sun (left)
            d.pieslice([mx - 34, my - 34, mx + 34, my + 34], -90, 90,
                       fill=(90, 98, 115))
            for i, it in enumerate(items):
                a = math.pi - i * (2 * math.pi / len(items))
                lx, ly = cx + (rx + 62) * math.cos(a), cy + (ry + 48) * math.sin(a)
                d.text((lx, ly), it["label"], font=small_font,
                       fill=(215, 228, 250), anchor="mm")
        img.save(os.path.join(out_dir, "frame_%04d.png" % n))
    return fps


def render_shot(shot, style, seg_path):
    dur = shot["duration"]
    audio = os.path.join(BASE, "assets", "narration_%d.mp3" % shot["index"])
    render_as = shot.get("render_as") or shot["shot_type"]
    filters = []
    inputs = []
    if render_as == "diagram" and shot.get("diagram_video"):
        inputs = ["-stream_loop", "-1", "-i",
                  os.path.join(BASE, shot["diagram_video"])]
        filters.append(
            "scale=%d:%d:force_original_aspect_ratio=increase,"
            "crop=%d:%d,fps=%d,trim=duration=%.3f,setpts=PTS-STARTPTS"
            % (W, H, W, H, FPS, dur))
    elif render_as == "diagram":
        frames_dir = os.path.join(BASE, "assets",
                                  "diagram_frames_%d" % shot["index"])
        fps = draw_diagram_frames(shot, dur, frames_dir)
        inputs = ["-framerate", str(fps), "-i",
                  os.path.join(frames_dir, "frame_%04d.png")]
        filters.append("fps=%d,trim=duration=%.3f,setpts=PTS-STARTPTS"
                       % (FPS, dur))
    elif render_as == "clip":
        inputs = ["-stream_loop", "-1", "-i",
                  os.path.join(BASE, "assets", "clip_%d.mp4" % shot["index"])]
        filters.append(
            "scale=%d:%d:force_original_aspect_ratio=increase,"
            "crop=%d:%d,fps=%d,trim=duration=%.3f,setpts=PTS-STARTPTS"
            % (W, H, W, H, FPS, dur))
    else:
        img = os.path.join(BASE, "assets", "image_%d.jpg" % shot["index"])
        if (shot.get("motion") or "").startswith("pan"):
            # zoompan generates frames from one still; an animated crop
            # needs the still looped at a frame rate or it renders 1 frame
            inputs = ["-loop", "1", "-framerate", str(FPS),
                      "-t", "%.3f" % dur, "-i", img]
        else:
            inputs = ["-i", img]
        filters.append(motion_filter(shot, dur))
    if shot["shot_type"] == "title":
        filters.append(title_filter(shot, style))
    filters.append(caption_filter(shot, style))
    filters.append("fade=t=in:st=0:d=0.35")
    filters.append("fade=t=out:st=%.3f:d=0.35" % max(dur - 0.35, 0))
    filters.append("format=yuv420p")
    afilter = (
        "aresample=48000,adelay=350|350,apad,atrim=0:%.3f,"
        "afade=t=in:st=0:d=0.15,afade=t=out:st=%.3f:d=0.3" % (dur, dur - 0.3)
    )
    run(["ffmpeg", "-y", "-v", "error"] + inputs + [
        "-i", audio,
        "-filter_complex",
        "[0:v]%s[v];[1:a]%s[a]" % (",".join(filters), afilter),
        "-map", "[v]", "-map", "[a]",
        "-t", "%.3f" % dur,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k",
        seg_path,
    ])


def main():
    style = CONFIG["style"]
    segments = []
    seg_dir = os.path.join(BASE, "assets", "segments_" + style["name"])
    os.makedirs(seg_dir, exist_ok=True)
    for shot in CONFIG["shots"]:
        seg = os.path.join(seg_dir, "seg_%d.mp4" % shot["index"])
        render_shot(shot, style, seg)
        segments.append(seg)
    out = os.path.join(BASE, CONFIG["output"])
    if len(segments) == 1:
        run(["ffmpeg", "-y", "-v", "error", "-i", segments[0],
             "-c", "copy", out])
        print("wrote", out)
        return
    # xfade chain (0.5s) + acrossfade
    inputs = []
    for seg in segments:
        inputs += ["-i", seg]
    fc = []
    offset = 0.0
    vlabel, alabel = "0:v", "0:a"
    for i in range(1, len(segments)):
        offset += CONFIG["shots"][i - 1]["duration"] - 0.5
        vout = "v%d" % i
        aout = "a%d" % i
        fc.append("[%s][%d:v]xfade=transition=fade:duration=0.5:offset=%.3f[%s]"
                  % (vlabel, i, offset, vout))
        fc.append("[%s][%d:a]acrossfade=d=0.5[%s]" % (alabel, i, aout))
        vlabel, alabel = vout, aout
    run(["ffmpeg", "-y", "-v", "error"] + inputs + [
        "-filter_complex", ";".join(fc),
        "-map", "[%s]" % vlabel, "-map", "[%s]" % alabel,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
        out,
    ])
    print("wrote", out)


if __name__ == "__main__":
    main()
