"""Generate a Manim scene for a diagram shot.

The director writes this scene to generated/diagram_scene.py and
renders it with Manim (720p) when Manim is installed; otherwise the
compositor's PIL animation renders the same spec. Either way the
diagram is code-rendered, and the scene source ships with the run.
"""

import json


def build_scene_source(spec, duration):
    """Return Manim scene source for a bars/steps/orbit diagram spec."""
    header = (
        '"""Generated Manim diagram scene: %s (%s)."""\n'
        "from manim import *\n"
        "import math\n\n"
        "SPEC = %r\n"
        "DURATION = %.2f\n\n\n"
        % (spec["title"], spec["kind"], json.dumps(spec), duration)
    )
    body = r'''
class DiagramScene(Scene):
    def construct(self):
        spec = __import__("json").loads(SPEC)
        self.camera.background_color = "#101626"
        title = Text(spec["title"], font_size=40, color=WHITE)
        title.to_edge(UP, buff=0.45)
        self.play(FadeIn(title, shift=DOWN * 0.2), run_time=0.7)
        items = spec["items"]
        if spec["kind"] == "bars":
            self.bars(items)
        elif spec["kind"] == "steps":
            self.steps(items)
        else:
            self.orbit(items)
        self.wait(max(DURATION - 0.7 - self._elapsed(), 0.5))

    def _elapsed(self):
        return getattr(self, "_t", 0.0)

    def _play(self, *anims, run_time=1.0, **kwargs):
        self.play(*anims, run_time=run_time, **kwargs)
        self._t = self._elapsed() + run_time

    def bars(self, items):
        max_v = max(it["value"] for it in items) or 1
        colors = [ORANGE, BLUE_B]
        bars = VGroup()
        labels = VGroup()
        values = VGroup()
        width = 1.5
        span = width * len(items) + 0.7 * (len(items) - 1)
        x0 = -span / 2 + width / 2
        base_y = -1.2
        for i, it in enumerate(items):
            h = 2.7 * it["value"] / max_v
            bar = Rectangle(width=width, height=max(h, 0.05),
                            fill_color=colors[i % 2], fill_opacity=0.95,
                            stroke_width=0)
            bar.move_to([x0 + i * (width + 0.7), base_y + h / 2, 0])
            bars.add(bar)
            wrapped = "\n".join(
                __import__("textwrap").wrap(it["label"], 13)[:2])
            lab = Text(wrapped, font_size=22, color=GREY_B,
                       line_spacing=0.8)
            lab.next_to(bar, DOWN, buff=0.18)
            labels.add(lab)
            val = Text("%g" % it["value"], font_size=30, color=WHITE)
            val.next_to(bar, UP, buff=0.15)
            values.add(val)
        axis = Line([-span / 2 - 0.4, base_y, 0], [span / 2 + 0.4, base_y, 0],
                    color=GREY_B, stroke_width=3)
        self._play(Create(axis), run_time=0.5)
        for bar, lab, val in zip(bars, labels, values):
            self._play(GrowFromEdge(bar, DOWN), FadeIn(lab), FadeIn(val),
                       run_time=0.8)

    def steps(self, items):
        rows = VGroup()
        for i, it in enumerate(items):
            num = Circle(radius=0.34, fill_color=ORANGE, fill_opacity=1,
                         stroke_width=0)
            digit = Text(str(i + 1), font_size=30, color=BLACK)
            digit.move_to(num.get_center())
            label = Text(it["label"], font_size=34, color=WHITE)
            row = VGroup(num, digit, label)
            label.next_to(num, RIGHT, buff=0.45)
            row.move_to([-3.4 + row.width / 2, 2.0 - i * 0.92, 0])
            rows.add(row)
        for row in rows:
            self._play(FadeIn(row, shift=RIGHT * 0.3), run_time=0.75)

    def orbit(self, items):
        center = np.array([0, 0.0, 0])
        earth = Circle(radius=0.72, fill_color=BLUE_D, fill_opacity=1,
                       stroke_width=0).move_to(center)
        earth_label = Text("Earth", font_size=26, color=WHITE)
        earth_label.move_to(center)
        path = Ellipse(width=7.8, height=3.2, color=GREY_B, stroke_width=3)
        path.move_to(center)
        sun = VGroup(*[
            Line([-6.7, center[1] - 1.1 + k * 0.55, 0],
                 [-5.95, center[1] - 1.1 + k * 0.55, 0],
                 color=ORANGE, stroke_width=6)
            for k in range(5)
        ])
        sun_label = Text("sunlight", font_size=26, color=ORANGE)
        sun_label.next_to(sun, UP, buff=0.2)
        self._play(Create(path), FadeIn(earth), FadeIn(earth_label),
                   FadeIn(sun), FadeIn(sun_label), run_time=0.9)
        labels = VGroup()
        for i, it in enumerate(items):
            a = math.pi + i * (2 * math.pi / len(items))
            pos = center + np.array([4.55 * math.cos(a), 1.95 * math.sin(a), 0])
            lab = Text(it["label"], font_size=27, color=GREY_A)
            lab.move_to(pos)
            labels.add(lab)
        self._play(FadeIn(labels), run_time=0.6)
        moon = Circle(radius=0.30, fill_color=GREY_A, fill_opacity=1,
                      stroke_width=0)
        shadow = Circle(radius=0.30, fill_color=GREY_D, fill_opacity=1,
                        stroke_width=0)
        start = center + np.array([-3.9, 0, 0])
        moon.move_to(start)
        shadow.move_to(start + RIGHT * 0.16)
        moon_group = VGroup(moon, shadow)
        self._play(FadeIn(moon_group), run_time=0.4)
        orbit_time = max(DURATION - self._elapsed() - 1.2, 2.0)
        motion_path = ParametricFunction(
            lambda t: np.array([-3.9 * math.cos(t),
                                center[1] - 1.6 * math.sin(t), 0]),
            t_range=[0, 2 * math.pi])
        self._play(MoveAlongPath(moon_group, motion_path),
                   run_time=orbit_time, rate_func=linear)
'''
    return header + body
