"""Offline smoke tests: plan parsing, cost ledger, fallback logic,
caption fit, vision-reply parsing, generated-code shape.

Run: python3 -m unittest discover -s tests -v   (from scripts/)
No network, no API key needed.
"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from compositor import DRAFT_STYLE, FIXED_STYLE, build_render_script, wrap_caption
from ledger import Ledger, text_cost
from manim_diagram import build_scene_source
from plan import extract_json, plan_messages, validate_plan, resolve_clip_shot
import visual_check
from pollinations_client import Client


def sample_plan_raw():
    return {
        "title": "Why the Moon Changes Shape",
        "shots": [
            {"narration": "Look up on a clear night and the Moon is rarely a perfect circle.",
             "image_prompt": "crescent moon over hills", "shot_type": "title",
             "motion": "zoom_in", "diagram": None},
            {"narration": "The Moon shines only because sunlight bounces off its rocky surface.",
             "image_prompt": "sunlight hitting the moon", "shot_type": "image",
             "motion": "pan_right", "diagram": None},
            {"narration": "As it orbits Earth, we see different parts of the lit half.",
             "image_prompt": "moon orbiting earth", "shot_type": "diagram",
             "motion": "zoom_in",
             "diagram": {"kind": "orbit", "title": "Moon phases",
                         "items": [{"label": "new", "value": 0},
                                   {"label": "first quarter", "value": 0},
                                   {"label": "full", "value": 0},
                                   {"label": "last quarter", "value": 0}]}},
            {"narration": "That slow reveal is what we call the phases of the Moon.",
             "image_prompt": "phases of the moon in a row", "shot_type": "clip",
             "motion": "zoom_in", "diagram": None},
            {"narration": "A full cycle takes about twenty nine and a half days.",
             "image_prompt": "calendar and moon", "shot_type": "image",
             "motion": "zoom_out", "diagram": None},
            {"narration": "So the Moon never changes, only our view of the sunlight does.",
             "image_prompt": "full moon over sea", "shot_type": "image",
             "motion": "zoom_in", "diagram": None},
        ],
    }


class PlanParsingTests(unittest.TestCase):
    def test_extract_plain_json(self):
        self.assertEqual(extract_json('{"a": 1}'), {"a": 1})

    def test_extract_fenced_json(self):
        self.assertEqual(extract_json('Here:\n```json\n{"a": 2}\n```\ndone'),
                         {"a": 2})

    def test_extract_json_with_prose(self):
        self.assertEqual(extract_json('Sure! {"a": 3} hope that helps'),
                         {"a": 3})

    def test_extract_rejects_garbage(self):
        with self.assertRaises(ValueError):
            extract_json("no json here")

    def test_plan_messages_render(self):
        msgs = plan_messages("the moon", n_shots=6, try_clip=True)
        self.assertIn("Exactly 6 shots", msgs[0]["content"])
        self.assertIn('"clip"', msgs[0]["content"])
        msgs = plan_messages("the moon", n_shots=6, try_clip=False)
        self.assertIn('No shot is "clip"', msgs[0]["content"])

    def test_validate_good_plan_with_clip(self):
        plan = validate_plan(sample_plan_raw(), n_shots=6, try_clip=True)
        self.assertEqual(plan["title"], "Why the Moon Changes Shape")
        self.assertEqual([s["index"] for s in plan["shots"]], [1, 2, 3, 4, 5, 6])
        self.assertEqual(plan["shots"][2]["diagram"]["kind"], "orbit")

    def test_validate_rejects_wrong_shot_count(self):
        raw = sample_plan_raw()
        raw["shots"] = raw["shots"][:5]
        with self.assertRaises(ValueError):
            validate_plan(raw, n_shots=6, try_clip=True)

    def test_validate_rejects_clip_when_disabled(self):
        with self.assertRaises(ValueError):
            validate_plan(sample_plan_raw(), n_shots=6, try_clip=False)

    def test_validate_rejects_missing_diagram(self):
        raw = sample_plan_raw()
        raw["shots"][2]["shot_type"] = "image"
        raw["shots"][2]["diagram"] = None
        with self.assertRaises(ValueError):
            validate_plan(raw, n_shots=6, try_clip=True)

    def test_validate_rejects_bars_without_values(self):
        raw = sample_plan_raw()
        raw["shots"][2]["diagram"] = {
            "kind": "bars", "title": "x",
            "items": [{"label": "a", "value": 0}] * 3}
        with self.assertRaises(ValueError):
            validate_plan(raw, n_shots=6, try_clip=True)

    def test_validate_rejects_short_narration(self):
        raw = sample_plan_raw()
        raw["shots"][1]["narration"] = "Too short."
        with self.assertRaises(ValueError):
            validate_plan(raw, n_shots=6, try_clip=True)


class FallbackTests(unittest.TestCase):
    def test_clip_refusal_falls_back(self):
        shot = {"index": 4, "shot_type": "clip"}
        resolved = resolve_clip_shot(shot, "HTTP 402: paid balance required")
        self.assertEqual(resolved["render_as"], "animated_fallback")
        self.assertIn("402", resolved["clip_refusal"])

    def test_clip_success_stays_clip(self):
        shot = {"index": 4, "shot_type": "clip"}
        resolved = resolve_clip_shot(shot, None)
        self.assertEqual(resolved["render_as"], "clip")
        self.assertIsNone(resolved["clip_refusal"])


class LedgerTests(unittest.TestCase):
    def test_total_and_by_kind(self):
        ledger = Ledger()
        ledger.add("image", "black-forest-labs/flux.1-schnell", "shot 1", 0.002)
        ledger.add("image", "black-forest-labs/flux.1-schnell", "shot 2", 0.002)
        ledger.add("clip_attempt", "alibaba/wan-2.2-fast", "refused", 0.0)
        self.assertAlmostEqual(ledger.total(), 0.004)
        self.assertAlmostEqual(ledger.by_kind()["image"], 0.004)
        self.assertEqual(ledger.by_kind()["clip_attempt"], 0.0)

    def test_text_cost_from_usage(self):
        usage = {"prompt_tokens": 1000, "completion_tokens": 500}
        cost = text_cost("openai/gpt-5.4-nano", usage)
        self.assertAlmostEqual(cost, 1000 * 0.00000015 + 500 * 0.0000009375)

    def test_text_cost_cached_tokens(self):
        usage = {"prompt_tokens": 1000, "completion_tokens": 0,
                 "prompt_tokens_details": {"cached_tokens": 400}}
        cost = text_cost("openai/gpt-5.4-nano", usage)
        self.assertAlmostEqual(cost, 600 * 0.00000015 + 400 * 0.000000015)

    def test_markdown_table_has_total(self):
        ledger = Ledger()
        ledger.add("tts", "openai/tts-1", "shot 1", 0.0015)
        self.assertIn("**0.001500**", ledger.markdown_table())

    def test_json_round_trip(self):
        ledger = Ledger()
        ledger.add("plan", "openai/gpt-5.4-nano", "plan", 0.001,
                   usage={"prompt_tokens": 10})
        data = json.loads(ledger.to_json())
        self.assertEqual(data["total_pollen"], 0.001)
        self.assertEqual(data["entries"][0]["usage"]["prompt_tokens"], 10)


class CaptionTests(unittest.TestCase):
    LONG = ("As the Moon travels around Earth, the angle of the sunlight "
            "changes, and so does the shape we see from the ground below.")

    def test_draft_style_single_line(self):
        self.assertNotIn("\n", wrap_caption(self.LONG, DRAFT_STYLE))

    def test_fixed_style_wraps_to_two_lines(self):
        wrapped = wrap_caption(self.LONG, FIXED_STYLE)
        self.assertLessEqual(len(wrapped.split("\n")), 2)

    def test_draft_caption_overflows_frame(self):
        width = visual_check.caption_pixel_width(self.LONG, DRAFT_STYLE)
        self.assertGreater(width, visual_check.FRAME_W)

    def test_wrap_never_drops_words(self):
        text = ("During a full Moon, Earth sits between the Sun and "
                "Moon, so we see the entire sunlit half - bright and steady.")
        wrapped = wrap_caption(text, FIXED_STYLE)
        self.assertEqual(wrapped.split(), text.split())
        self.assertLessEqual(len(wrapped.split("\n")), 2)

    def test_fixed_caption_fits_safe_area(self):
        width = visual_check.caption_pixel_width(self.LONG, FIXED_STYLE)
        usable = visual_check.FRAME_W - 2 * visual_check.SAFE_MARGIN_PX
        self.assertLessEqual(width, usable)


class VisualCheckTests(unittest.TestCase):
    def test_parse_vision_issues(self):
        reply = json.dumps({"issues": [
            {"shot": 2, "kind": "caption_overflow", "detail": "cut off"}],
            "verdict": "fix"})
        result = visual_check.parse_vision_reply(reply)
        self.assertEqual(result["issues"][0]["kind"], "caption_overflow")
        self.assertEqual(result["issues"][0]["source"], "vision")

    def test_parse_vision_pass(self):
        result = visual_check.parse_vision_reply(
            '{"issues": [], "verdict": "pass"}')
        self.assertEqual(result["issues"], [])
        self.assertEqual(result["verdict"], "pass")

    def test_parse_vision_garbage(self):
        result = visual_check.parse_vision_reply("looks fine to me")
        self.assertEqual(result["verdict"], "unparsed")

    def test_decide_fix_on_caption_issue(self):
        needs, _reason = visual_check.decide_fix(
            [{"shot": 1, "kind": "caption_overflow", "detail": "x"}])
        self.assertTrue(needs)

    def test_decide_no_fix_on_mismatch_only(self):
        needs, _reason = visual_check.decide_fix(
            [{"shot": 1, "kind": "mismatch", "detail": "x"}])
        self.assertFalse(needs)

    def test_shot_start_times_with_xfade(self):
        shots = [{"duration": 8.0}, {"duration": 8.0}, {"duration": 8.0}]
        starts = visual_check.shot_start_times(shots)
        self.assertEqual([s for s, _d in starts], [0.0, 7.5, 15.0])


class GeneratedCodeTests(unittest.TestCase):
    def _plan(self):
        plan = validate_plan(sample_plan_raw(), n_shots=6, try_clip=True)
        for shot in plan["shots"]:
            shot["duration"] = 8.0
            shot["render_as"] = ("animated_fallback"
                                 if shot["shot_type"] == "clip"
                                 else shot["shot_type"])
        return plan

    def test_render_script_compiles_and_embeds_config(self):
        src = build_render_script(self._plan(), FIXED_STYLE, "video.mp4")
        compile(src, "render_fixed.py", "exec")
        self.assertIn("Why the Moon Changes Shape", src)
        self.assertIn("xfade", src)
        self.assertIn("drawtext", src)

    def test_render_script_draft_vs_fixed_caption(self):
        draft = build_render_script(self._plan(), DRAFT_STYLE, "video_draft.mp4")
        self.assertIn('"caption_box": false', draft)
        fixed = build_render_script(self._plan(), FIXED_STYLE, "video.mp4")
        self.assertIn('"caption_box": true', fixed)

    def test_manim_scene_compiles(self):
        spec = {"kind": "orbit", "title": "Moon phases",
                "items": [{"label": "new", "value": 0}] * 4}
        src = build_scene_source(spec, 8.0)
        compile(src, "diagram_scene.py", "exec")
        self.assertIn("DiagramScene", src)

    def test_manim_bars_scene_compiles(self):
        spec = {"kind": "bars", "title": "Sizes",
                "items": [{"label": "a", "value": 3},
                          {"label": "b", "value": 5},
                          {"label": "c", "value": 2}]}
        compile(build_scene_source(spec, 8.0), "diagram_scene.py", "exec")


if __name__ == "__main__":
    unittest.main()


class _FakeResponse:
    def __init__(self, status, body, headers=None):
        self.status = status
        self._body = body
        self.headers = headers or {"Content-Length": str(len(body))}
        self._pos = 0

    def read(self, amt=-1):
        if amt is None or amt < 0:
            amt = len(self._body) - self._pos
        chunk = self._body[self._pos:self._pos + amt]
        self._pos += len(chunk)
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class ResumeTests(unittest.TestCase):
    def test_truncated_download_resumes_with_range(self):
        full = b"x" * 1000
        calls = []

        def opener(request, timeout=None):
            calls.append(request.headers.get("Range"))
            if len(calls) == 1:
                # server promises 1000 bytes, connection dies at 400
                return _FakeResponse(200, full[:400],
                                     {"Content-Length": "1000"})
            start = int(request.headers["Range"].split("=")[1].rstrip("-"))
            return _FakeResponse(206, full[start:])

        client = Client(api_key="test", opener=opener)
        _status, _headers, body = client._request("https://example.test/img")
        self.assertEqual(body, full)
        self.assertEqual(calls, [None, "bytes=400-"])

    def test_range_ignored_restarts_cleanly(self):
        full = b"y" * 500
        calls = []

        def opener(request, timeout=None):
            calls.append(request.headers.get("Range"))
            if len(calls) == 1:
                return _FakeResponse(200, full[:200],
                                     {"Content-Length": "500"})
            return _FakeResponse(200, full)  # ignores Range

        client = Client(api_key="test", opener=opener)
        _status, _headers, body = client._request("https://example.test/img")
        self.assertEqual(body, full)


class SignInTests(unittest.TestCase):
    def test_device_flow_signs_in_and_caches_key(self):
        import tempfile
        from pollinations_client import sign_in

        calls = []

        def opener(request, timeout=None):
            calls.append((request.full_url,
                          json.loads(request.data.decode("utf-8"))))
            if request.full_url.endswith("/api/device/code"):
                body = {"device_code": "dev-1", "user_code": "ABCD-1234",
                        "verification_uri_complete":
                            "https://enter.pollinations.ai/device"
                            "?user_code=ABCD-1234",
                        "expires_in": 1800, "interval": 1}
            elif len(calls) == 2:
                body = {"error": "authorization_pending"}
            else:
                body = {"access_token": "sk_test", "token_type": "bearer"}
            return _FakeResponse(200, json.dumps(body).encode("utf-8"))

        printed = []
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "credentials.json")
            key = sign_in(opener=opener, sleep=lambda _s: None,
                          print_fn=printed.append,
                          credentials_path=path)
            self.assertEqual(key, "sk_test")
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh), {"apiKey": "sk_test"})
        # Scoped request, and the user is shown where to approve.
        self.assertEqual(calls[0][1]["models"], "text,image,audio,video")
        self.assertTrue(any("user_code=ABCD-1234" in line
                            for line in printed))
        self.assertNotIn("sk_test", " ".join(printed))
