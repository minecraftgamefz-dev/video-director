"""Generated render script - video director run.

Title: Why the Moon Changes Shape
Caption style: fixed
Re-run with: python3 render_fixed.py  (assets must sit in ../assets/)
"""

CONFIG_JSON = '{\n "title": "Why the Moon Changes Shape",\n "style": {\n  "name": "fixed",\n  "caption_fontsize": 30,\n  "caption_wrap_chars": 54,\n  "caption_box": true,\n  "caption_y_offset": 96,\n  "title_fontsize": 52\n },\n "shots": [\n  {\n   "index": 1,\n   "narration": "The Moon always reflects sunlight, but from Earth we see different portions as it orbits.",\n   "image_prompt": "Cinematic 16:9 night sky with a bright crescent-like Moon over a calm ocean shoreline, faint stars, soft clouds, warm moonlit glow on wet sand, shallow atmospheric perspective, high realism, gentle filmic color grading, no text or words anywhere",\n   "shot_type": "title",\n   "motion": "zoom_in",\n   "diagram": null,\n   "audio_duration": 5.4,\n   "duration": 6.3,\n   "render_as": "title",\n   "caption_text": "The Moon always reflects sunlight, but from Earth we\\nsee different portions as it orbits."\n  },\n  {\n   "index": 2,\n   "narration": "Half the Moon is lit by the Sun at all times, yet Earth views only the angled slice.",\n   "image_prompt": "High-detail 16:9 scene showing Sun on the left casting light toward the Moon in the center, with a clear day-night boundary on the lunar surface, Earth on the right observing at an angle, cinematic lighting, realistic shadows and highlights, starfield background, no labels or text",\n   "shot_type": "image",\n   "motion": "pan_right",\n   "diagram": null,\n   "audio_duration": 5.328,\n   "duration": 6.228,\n   "render_as": "image",\n   "caption_text": "Half the Moon is lit by the Sun at all times, yet\\nEarth views only the angled slice."\n  },\n  {\n   "index": 3,\n   "narration": "As the Moon moves, the illuminated fraction we see grows and shrinks, taking about 29.5 days.",\n   "image_prompt": "Cinematic 16:9 sequence-like still: Earth and Moon in space with curved orbital path, the Moon shown at several positions with smooth changing shading on its surface, subtle star parallax, vivid but natural lighting, dreamy realism, no text or words",\n   "shot_type": "image",\n   "motion": "pan_left",\n   "diagram": null,\n   "audio_duration": 6.144,\n   "duration": 7.044,\n   "render_as": "image",\n   "caption_text": "As the Moon moves, the illuminated fraction we see\\ngrows and shrinks, taking about 29.5 days."\n  },\n  {\n   "index": 4,\n   "narration": "Here\\u2019s the key idea: new starts at 0% lit, then first quarter is 50%, full reaches 100%, last quarter returns.",\n   "image_prompt": "A quiet 16:9 space scene with Earth and Moon, soft rim lighting, and a clean sense of scale; keep the image empty of any text, focusing mood and depth so a diagram can clarify the mechanism nearby.",\n   "shot_type": "diagram",\n   "motion": "zoom_out",\n   "diagram": {\n    "kind": "bars",\n    "title": "Moon phases illuminated fraction",\n    "items": [\n     {\n      "label": "New",\n      "value": 0.0\n     },\n     {\n      "label": "First quarter",\n      "value": 50.0\n     },\n     {\n      "label": "Full",\n      "value": 100.0\n     },\n     {\n      "label": "Last quarter",\n      "value": 50.0\n     }\n    ]\n   },\n   "audio_duration": 8.016,\n   "duration": 8.916,\n   "render_as": "diagram",\n   "diagram_video": "assets/diagram.mp4",\n   "caption_text": "Here\\u2019s the key idea: new starts at 0% lit, then first\\nquarter is 50%, full reaches 100%, last quarter returns."\n  },\n  {\n   "index": 5,\n   "narration": "When the Moon lines up between Earth and Sun, the lit side faces away, so it looks dark.",\n   "image_prompt": "Cinematic 16:9 night landscape with Earth implied by a distant horizon glow, the Moon positioned close to the Sun\\u2019s direction in the sky with faint solar halo above, the Moon\\u2019s far side illuminated but turned away from the viewer, subtle lens bloom, realistic shadows, no text or words",\n   "shot_type": "image",\n   "motion": "zoom_in",\n   "diagram": null,\n   "audio_duration": 5.664,\n   "duration": 6.564,\n   "render_as": "image",\n   "caption_text": "When the Moon lines up between Earth and Sun, the lit\\nside faces away, so it looks dark."\n  },\n  {\n   "index": 6,\n   "narration": "During a full Moon, Earth sits between the Sun and Moon, so we see the entire sunlit half\\u2014bright and steady.",\n   "image_prompt": "Moving cinematic 16:9 shot: camera sweeps through a starry sky toward a bright full Moon as the Sun\\u2019s rays stream past in the background; the lunar surface texture and glow intensify while Earth\\u2019s silhouette subtly aligns in perspective, smooth motion blur, high realism, no text or words",\n   "shot_type": "clip",\n   "motion": "pan_right",\n   "diagram": null,\n   "audio_duration": 6.288,\n   "duration": 7.188,\n   "render_as": "animated_fallback",\n   "clip_refusal": "HTTP 402: {\\"success\\":false,\\"error\\":{\\"message\\":\\"This model uses the paid balance only. This request needs $0.0500 available. You have $0.0000. Top up (https://enter.pollinations.ai/top-up?ref=agent_low_balance_topup).\\",\\"code\\":\\"INSUFFICIENT_BALANCE\\",\\"timestamp\\":\\"2026-12-15T11:52:46.270Z\\",\\"fixUrl\\":\\"https://enter.pollinations.ai/top-up?ref=agent_low_balance_topup\\"},\\"status\\":402}",\n   "caption_text": "During a full Moon, Earth sits between the Sun and\\nMoon, so we see the entire sunlit half\\u2014bright and\\nsteady."\n  }\n ],\n "output": "video.mp4",\n "font": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"\n}'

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
