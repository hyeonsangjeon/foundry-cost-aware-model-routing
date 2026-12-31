#!/usr/bin/env python3
"""Generate one animated explainer GIF per experiment.

Each experiment gets a *distinct* visual metaphor so they never look alike:

  hero          a live 100-task histogram stacking across the five tiers
  curated       five readable rows, each routed to its real cheapest-passing model
  ensemble      the model pool across six tasks, with an all-attempts cost meter
  adaptive      a rotating knob comparing full comparisons with sequential attempts
  limits        the cheapest candidate fails every task, so both selected costs are equal
  model-router  two pass-rate gauges, one up-front pick (52%) vs checked routing (100%)

The titles repeat the page titles in docs/en/lab-notebook. Korean pages show the same
files, so keep the English short and plain.

Every number is the offline projection (labels.measured=false) and is taken from
`cost-router experiment run <name> --json/--ledger`. Frames are drawn with Pillow
and assembled into an optimised looping GIF with ffmpeg (palettegen/paletteuse).
"""

from __future__ import annotations

import math
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

W, H = 1120, 640
FRAMES = 40
FPS = 16

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
BG = (11, 20, 34)
INK = (226, 232, 240)
MUTED = (129, 146, 163)
FAINT = (34, 48, 69)
BLUE = (59, 125, 216)
RED = (229, 72, 77)
GREEN = (46, 204, 113)
AMBER = (240, 160, 32)

TIERS = [
    ("mini-fast", (200, 146, 43)),
    ("swift-coder", (46, 139, 87)),
    ("balanced-pro", (59, 125, 216)),
    ("deep-reasoner", (123, 82, 201)),
    ("premium-max", (192, 57, 43)),
]
TIER_COLOR = {name: col for name, col in TIERS}

# ---- offline projection data (from `experiment run <name> --json/--ledger`) ----
HERO_HIST = [19, 14, 34, 26, 7]  # tasks resolved per tier (sums to 100)
CURATED_ROWS = [
    ("Write slugify", "mini-fast", 0.000487, "clean-first"),
    ("Patch parse_duration", "balanced-pro", 0.032793, "tie-broken"),
    ("Plan pagination", "balanced-pro", 0.014663, "escalated"),
    ("Review retry delays", "mini-fast", 0.000215, "clean-first"),
    ("Test merge_intervals", "balanced-pro", 0.006880, "escalated"),
]
REASON_TEXT = {
    "clean-first": "passed first try",
    "escalated": "passed after retrying",
    "tie-broken": "cheapest of a tie",
}
ENSEMBLE_WINNERS = [("swift-coder", 2), ("balanced-pro", 3), ("deep-reasoner", 1)]

_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key not in _FONT_CACHE:
        name = {
            "mono": "DejaVuSansMono.ttf",
            "monob": "DejaVuSansMono-Bold.ttf",
            "sansb": "DejaVuSans-Bold.ttf",
            "sans": "DejaVuSans.ttf",
        }[kind]
        _FONT_CACHE[key] = ImageFont.truetype(os.path.join(FONT_DIR, name), size)
    return _FONT_CACHE[key]


def blend(a: tuple, b: tuple, f: float) -> tuple:
    f = max(0.0, min(1.0, f))
    return tuple(round(a[i] + (b[i] - a[i]) * f) for i in range(3))


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def glow_dot(d: ImageDraw.ImageDraw, x: float, y: float, r: float, color: tuple) -> None:
    d.ellipse([x - r - 6, y - r - 6, x + r + 6, y + r + 6], fill=blend(BG, color, 0.22))
    d.ellipse([x - r - 3, y - r - 3, x + r + 3, y + r + 3], fill=blend(BG, color, 0.5))
    d.ellipse([x - r, y - r, x + r, y + r], fill=color)


def node(d: ImageDraw.ImageDraw, cx: float, cy: float, w: float, h: float,
         label: str, accent: tuple, sub: str | None = None, glow: bool = False) -> None:
    box = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
    d.rounded_rectangle(box, radius=10, fill=blend(BG, accent, 0.16 if glow else 0.10),
                        outline=accent, width=2)
    if sub:
        d.text((cx, cy - 9), label, font=font("monob", 15), fill=INK, anchor="mm")
        d.text((cx, cy + 11), sub, font=font("mono", 12), fill=blend(INK, accent, 0.6), anchor="mm")
    else:
        d.text((cx, cy), label, font=font("monob", 15), fill=INK, anchor="mm")


def flow(d: ImageDraw.ImageDraw, x0: float, x1: float, y: float, t: float,
         color: tuple, n: int = 3) -> None:
    d.line([x0, y, x1, y], fill=blend(BG, INK, 0.28), width=3)
    for i in range(n):
        frac = ((i / n) + t) % 1.0
        glow_dot(d, x0 + frac * (x1 - x0), y, 5, color)


def seg_width(segments: list[tuple[str, ImageFont.FreeTypeFont, tuple]]) -> float:
    return sum(f.getlength(s) for s, f, _ in segments)


def draw_segments(d: ImageDraw.ImageDraw, x: float, y: float,
                  segments: list[tuple[str, ImageFont.FreeTypeFont, tuple]]) -> None:
    for s, f, c in segments:
        d.text((x, y), s, font=f, fill=c, anchor="lm")
        x += f.getlength(s)


def pill(d: ImageDraw.ImageDraw, x: float, y: float, text: str, fg: tuple, bg: tuple,
         fnt: ImageFont.FreeTypeFont, pad: int = 8) -> float:
    w = fnt.getlength(text)
    d.rounded_rectangle([x, y, x + w + 2 * pad, y + fnt.size + 8], radius=8, fill=bg)
    d.text((x + pad, y + 4 + fnt.size / 2), text, font=fnt, fill=fg, anchor="lm")
    return x + w + 2 * pad


def meter(d: ImageDraw.ImageDraw, x: float, y: float, w: float, frac: float,
          color: tuple, label: str, sub: str | None = None) -> None:
    d.rounded_rectangle([x, y, x + w, y + 12], radius=6, fill=FAINT)
    fw = max(0.0, min(1.0, frac)) * w
    if fw > 4:
        d.rounded_rectangle([x, y, x + fw, y + 12], radius=6, fill=color)
    d.text((x, y - 8), label, font=font("mono", 12), fill=MUTED, anchor="lb")
    if sub:
        d.text((x + w, y - 8), sub, font=font("monob", 12), fill=color, anchor="rb")


def panel(d: ImageDraw.ImageDraw, x0, y0, x1, y1, accent: tuple, label: str) -> None:
    d.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=blend(BG, accent, 0.06),
                        outline=blend(BG, accent, 0.4), width=1)
    pill(d, x0 + 20, y0 + 14, label, blend(INK, accent, 0.7), blend(BG, accent, 0.20),
         font("monob", 13))


def arc_gauge(d: ImageDraw.ImageDraw, cx, cy, r, frac, color, center, sub) -> None:
    box = [cx - r, cy - r, cx + r, cy + r]
    d.arc(box, 0, 360, fill=FAINT, width=18)
    if frac > 0.001:
        d.arc(box, -90, -90 + 360 * frac, fill=color, width=18)
    d.text((cx, cy - 6), center, font=font("monob", 34), fill=color, anchor="mm")
    d.text((cx, cy + 26), sub, font=font("mono", 13), fill=MUTED, anchor="mm")


def knob(d: ImageDraw.ImageDraw, cx, cy, r, prog, accent) -> None:
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=blend(BG, accent, 0.12),
              outline=blend(BG, accent, 0.5), width=3)
    d.ellipse([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14],
              fill=blend(BG, accent, 0.18), outline=accent, width=2)
    ang = math.radians(-150 + 120 * prog)
    ex, ey = cx + (r - 22) * math.cos(ang), cy + (r - 22) * math.sin(ang)
    d.line([cx, cy, ex, ey], fill=accent, width=6)
    glow_dot(d, ex, ey, 6, accent)
    for lab, a, on in (("0.75", -150, prog < 0.5), ("1.10", -30, prog >= 0.5)):
        rr = math.radians(a)
        tx, ty = cx + (r + 28) * math.cos(rr), cy + (r + 28) * math.sin(rr)
        d.text((tx, ty), lab, font=font("monob", 13),
               fill=accent if on else MUTED, anchor="mm")


def header(d, spec, t) -> None:
    ta, tb = spec["title_a"], spec["title_b"]
    d.text((48, 40), ta, font=font("sansb", 27), fill=INK, anchor="lm")
    wa = font("sansb", 27).getlength(ta + " ")
    d.text((48 + wa, 40), tb, font=font("sansb", 27), fill=(90, 160, 246), anchor="lm")
    d.text((48, 82), spec["subtitle"], font=font("mono", 15), fill=MUTED, anchor="lm")
    pill(d, 48, 104, "Calculated offline, no model was called", blend(INK, AMBER, 0.5),
         blend(BG, AMBER, 0.14), font("mono", 12))
    scoreboard(d, spec)
    d.line([40, 138, W - 40, 138], fill=FAINT, width=1)
    d.rounded_rectangle([40, 137, 40 + (W - 80) * t, 140], radius=2, fill=blend(BG, INK, 0.4))


def scoreboard(d, spec) -> None:
    a, b, ac, bc = spec["score"]
    fb = font("monob", 26)
    segs = [(a, fb, ac), ("  →  ", font("mono", 22), MUTED), (b, fb, bc)]
    draw_segments(d, W - 40 - seg_width(segs), 52, segs)
    d.text((W - 40, 92), spec["score_note"], font=font("monob", 15), fill=AMBER, anchor="rm")


def counter(d, x, y, label, value_text, color) -> None:
    d.text((x, y), label, font=font("mono", 12), fill=MUTED, anchor="lm")
    d.text((x, y + 22), value_text, font=font("monob", 24), fill=color, anchor="lm")


# ---- per-experiment scenes ---------------------------------------------------

def draw_hero(d, t, spec):
    panel(d, 40, 160, W - 40, 600, GREEN, "Which model was selected for the 100 tasks")
    base = 560
    max_h, max_c = 278, max(HERO_HIST)
    centers = [160 + 200 * i for i in range(5)]
    d.text((70, 212), "Always using the most expensive candidate costs $2.23 "
           "(50 balanced-pro, 33 deep-reasoner, 17 premium-max).",
           font=font("mono", 13), fill=MUTED, anchor="lm")
    d.text((70, 229), "Routing costs $1.66 for the 100 selected answers and "
           "$3.36 for all 254 attempts.",
           font=font("mono", 13), fill=MUTED, anchor="lm")
    for i, (name, col) in enumerate(TIERS):
        cx = centers[i]
        grow = ease(min(1.0, (t - 0.05 * i) / 0.6))
        h = (HERO_HIST[i] / max_c) * max_h * grow
        d.rounded_rectangle([cx - 58, base - h, cx + 58, base], radius=8,
                            fill=blend(BG, col, 0.55), outline=col, width=2)
        shown = round(HERO_HIST[i] * grow)
        d.text((cx, base - h - 16), str(shown), font=font("monob", 20), fill=col, anchor="mm")
        d.text((cx, base + 18), name, font=font("mono", 12), fill=INK, anchor="mm")
    d.line([100, base, W - 100, base], fill=blend(BG, INK, 0.3), width=2)


def draw_curated(d, t, spec):
    panel(d, 40, 160, W - 40, 600, GREEN,
          "The model selected for each task")
    rows_y = [230, 300, 370, 440, 510]
    reason_col = {"clean-first": GREEN, "escalated": AMBER, "tie-broken": BLUE}
    for i, (cls, model, cost, reason) in enumerate(CURATED_ROWS):
        y = rows_y[i]
        prog = ease(min(1.0, (t - 0.06 * i) / 0.55))
        d.rounded_rectangle([70, y - 22, 250, y + 22], radius=9, fill=blend(BG, BLUE, 0.10),
                            outline=blend(BG, BLUE, 0.5), width=1)
        d.text((160, y), cls, font=font("monob", 13), fill=INK, anchor="mm")
        d.line([250, y, 700, y], fill=blend(BG, INK, 0.2), width=2)
        col = TIER_COLOR[model]
        landed = prog >= 0.999
        dot_x = 262 + (688 - 262) * prog
        glow_dot(d, dot_x, y, 5, col)
        mbox = [730, y - 20, 900, y + 20]
        d.rounded_rectangle(mbox, radius=9,
                            fill=blend(BG, col, 0.16 if landed else 0.05),
                            outline=col if landed else blend(BG, col, 0.4),
                            width=2 if landed else 1)
        d.text((815, y), model, font=font("monob", 13),
               fill=INK if landed else MUTED, anchor="mm")
        if landed:
            d.text((916, y - 9), f"${cost:.6f}", font=font("mono", 13), fill=INK, anchor="lm")
            d.text((916, y + 10), REASON_TEXT[reason], font=font("mono", 12),
                   fill=reason_col[reason], anchor="lm")


def _fan(d, x_app, x_cmp, y, t, spread):
    ys = [y - spread, y - spread / 2, y, y + spread / 2, y + spread]
    x_out = x_app + 55
    x_in = x_cmp - 50
    x_cand = round(x_out + 0.44 * (x_in - x_out))
    for i, (name, col) in enumerate(TIERS):
        line_col = blend(BG, col, 0.5)
        chip_l, chip_r = x_cand - 64, x_cand + 64
        d.line([x_out, y, chip_l, ys[i]], fill=line_col, width=2)
        d.line([chip_r, ys[i], x_in, y], fill=line_col, width=2)
        for k in range(2):
            frac = ((k / 2) + t + i * 0.13) % 1.0
            glow_dot(d, x_out + frac * (chip_l - x_out),
                     y + frac * (ys[i] - y), 4, col)
        d.rounded_rectangle([chip_l, ys[i] - 15, chip_r, ys[i] + 15], radius=8,
                            fill=blend(BG, col, 0.18), outline=col, width=2)
        d.text((x_cand, ys[i]), name, font=font("mono", 12), fill=INK, anchor="mm")
    node(d, x_app, y, 108, 48, "6 tasks", BLUE, sub="20 attempts")
    d.rounded_rectangle([x_cmp - 50, y - 24, x_cmp + 50, y + 24], radius=10,
                        fill=blend(BG, AMBER, 0.14), outline=AMBER, width=2)
    d.text((x_cmp, y - 5), "compare", font=font("monob", 13), fill=INK, anchor="mm")
    d.text((x_cmp, y + 11), "every answer", font=font("mono", 10), fill=blend(INK, AMBER, 0.6),
           anchor="mm")


def draw_ensemble(d, t, spec):
    panel(d, 40, 160, W - 40, 600, GREEN,
          "Six tasks with three or four candidates each, five models in all")
    y = 336
    _fan(d, 128, 662, y, t, spread=116)
    flow(d, 712, 866, y, t, GREEN, n=2)
    node(d, 946, y, 150, 52, "keep one", GREEN, sub="cheapest to pass", glow=True)
    d.text((150, 498), "selected:", font=font("mono", 13), fill=MUTED, anchor="lm")
    x = 280
    for name, cnt in ENSEMBLE_WINNERS:
        x = pill(d, x, 488, f"{cnt}x {name}", INK, blend(BG, TIER_COLOR[name], 0.28),
                 font("monob", 12)) + 10
    tax = ease(min(1.0, t / 0.8)) * 3.74
    meter(d, 150, 560, 360, tax / 4.0, AMBER, "Cost of all attempts vs selected answers",
          sub=f"{tax:3.2f}x")
    d.text((540, 566), "$0.133 for 6 selected answers, $0.497 for all 20 attempts",
           font=font("mono", 12), fill=MUTED, anchor="lm")


def draw_adaptive(d, t, spec):
    panel(d, 40, 160, W - 40, 600, GREEN, "Both settings select the same models")
    on = t < 0.5
    dial_prog = ease(t)
    accent = AMBER if on else GREEN
    d.text((250, 240), "compare_min_value", font=font("monob", 15), fill=INK, anchor="mm")
    knob(d, 250, 380, 92, dial_prog, accent)
    d.text((250, 495), "set to 0.75" if on else "set to 1.10",
           font=font("monob", 14), fill=accent, anchor="mm")
    d.text((460, 240), "Compare every candidate" if on else "Check candidates in order",
           font=font("sansb", 22), fill=INK, anchor="lm")
    meter(d, 460, 325, 500, 1 if on else 13 / 20, accent, "Attempts across six tasks",
          sub="20 attempts" if on else "13 attempts")
    meter(d, 460, 405, 500, 1 if on else 0.187694 / 0.496812, accent, "Cost of all attempts",
          sub="$0.497" if on else "$0.188")
    meter(d, 460, 485, 500, 0.132801 / 0.496812, GREEN, "Cost of selected answers",
          sub="$0.133")
    d.text((460, 547), "14 of the 20 answers weren't selected" if on
           else "7 of the 13 attempts failed",
           font=font("monob", 15), fill=accent, anchor="lm")


def draw_limits(d, t, spec):
    panel(d, 40, 160, W - 40, 380, RED, "The cheapest candidate fails on every task")
    yy = 300
    for i, name in enumerate(("mini-fast", "swift-coder")):
        cx = 180 + i * 210
        col = TIER_COLOR[name]
        d.rounded_rectangle([cx - 80, yy - 26, cx + 80, yy + 26], radius=10,
                            fill=blend(BG, RED, 0.10), outline=blend(BG, col, 0.5), width=2)
        d.text((cx, yy - 6), name, font=font("monob", 14), fill=INK, anchor="mm")
        d.text((cx, yy + 12), "failed", font=font("monob", 12), fill=RED, anchor="mm")
    pill(d, 510, yy - 16, "Using only the cheapest costs $0.020 and passes 0 of 6",
         blend(INK, RED, 0.5), blend(BG, RED, 0.16), font("monob", 13))
    d.text((510, yy + 24), "We wrote the checks so only the most expensive candidate passes.",
           font=font("mono", 13), fill=MUTED, anchor="lm")
    panel(d, 40, 396, W - 40, 600, GREEN,
          "Cost of the selected answers (both select the same models)")
    prog = ease(min(1.0, t / 0.8))
    for i, (lab, col) in enumerate((("most expensive every time", RED),
                                    ("routing, selected answers", GREEN))):
        by = 470 + i * 60
        d.text((70, by), lab, font=font("mono", 13), fill=MUTED, anchor="lm")
        d.rounded_rectangle([360, by - 12, 360 + 560 * prog, by + 12], radius=6,
                            fill=blend(BG, col, 0.7))
        d.text((930, by), "$0.2368", font=font("monob", 14), fill=INK, anchor="lm")
    d.text((360, 560), "All 20 attempts together cost $0.4665", font=font("monob", 14),
           fill=AMBER, anchor="lm")


def draw_model_router(d, t, spec):
    panel(d, 40, 160, W - 40, 600, BLUE, "Pass rate on 100 synthetic tasks")
    prog = ease(min(1.0, t / 0.8))
    arc_gauge(d, 320, 400, 108, prog * 0.52, AMBER, f"{prog * 52:.0f}%", "passed")
    arc_gauge(d, 800, 400, 108, prog, GREEN, f"{prog * 100:.0f}%", "passed")
    d.text((320, 250), "Pick a model once", font=font("monob", 14), fill=INK, anchor="mm")
    d.text((320, 272), "by a fixed rule, before any check", font=font("mono", 12),
           fill=MUTED, anchor="mm")
    d.text((320, 540), "$1.59 for 100 picks, no retries", font=font("mono", 13),
           fill=MUTED, anchor="mm")
    d.text((800, 250), "Check, then choose", font=font("monob", 14), fill=INK, anchor="mm")
    d.text((800, 272), "74 tasks in order, 26 compared in full", font=font("mono", 12),
           fill=MUTED, anchor="mm")
    d.text((800, 540), "$1.66 for the selected answers", font=font("mono", 13),
           fill=MUTED, anchor="mm")
    d.text((560, 380), "+48", font=font("monob", 30), fill=GREEN, anchor="mm")
    d.text((560, 410), "percentage", font=font("mono", 12), fill=MUTED, anchor="mm")
    d.text((560, 427), "points", font=font("mono", 12), fill=MUTED, anchor="mm")
    d.text((800, 564), "$3.36 for all 254 attempts", font=font("mono", 13),
           fill=MUTED, anchor="mm")


SPECS = {
    "hero": {
        "title_a": "01", "title_b": "Trying the cheapest model first",
        "subtitle": "100 synthetic tasks, compared with always using the most expensive candidate",
        "score": ("$2.23", "$1.66", RED, GREEN), "score_note": "25.5% lower, 100% passed",
        "reproduce": "cost-router experiment run hero", "draw": draw_hero,
    },
    "curated": {
        "title_a": "02", "title_b": "Following five routing decisions",
        "subtitle": "Five tasks with check results we wrote by hand",
        "score": ("$0.127", "$0.055", RED, GREEN), "score_note": "56.7% lower, 100% passed",
        "reproduce": "cost-router experiment run curated", "draw": draw_curated,
    },
    "ensemble": {
        "title_a": "05", "title_b": "What it costs to call every candidate",
        "subtitle": "Six synthetic tasks, selected answers compared with all attempts",
        "score": ("$0.133", "$0.497", GREEN, AMBER), "score_note": "3.74x the selected cost",
        "reproduce": "cost-router experiment run ensemble", "draw": draw_ensemble,
    },
    "adaptive": {
        "title_a": "06", "title_b": "Stopping at the first pass",
        "subtitle": "Six synthetic tasks, every candidate compared or checked in order",
        "score": ("$0.497", "$0.188", AMBER, GREEN), "score_note": "cost of all attempts",
        "reproduce": "cost-router experiment run adaptive", "draw": draw_adaptive,
    },
    "limits": {
        "title_a": "04", "title_b": "Six tasks where routing saved nothing",
        "subtitle": "Six synthetic tasks that only the most expensive candidate passes",
        "score": ("$0.237", "$0.237", RED, RED), "score_note": "0.0% saved, 100% passed",
        "reproduce": "cost-router experiment run limits", "draw": draw_limits,
    },
    "model-router": {
        "title_a": "07", "title_b": "Picking once versus checking first",
        "subtitle": "100 synthetic tasks, the same check results for both",
        "score": ("52%", "100%", AMBER, GREEN),
        "score_note": "+48 percentage points",
        "reproduce": "cost-router experiment run single-call", "draw": draw_model_router,
    },
}


def render_experiment(spec, outdir):
    os.makedirs(outdir, exist_ok=True)
    for fi in range(FRAMES):
        t = fi / FRAMES
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        header(d, spec, t)
        spec["draw"](d, t, spec)
        d.text((W / 2, H - 20), spec["reproduce"], font=font("mono", 13), fill=MUTED, anchor="mm")
        img.save(os.path.join(outdir, f"f_{fi:03d}.png"))


def assemble_gif(outdir, gif_path):
    palette = os.path.join(outdir, "palette.png")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
         "-i", os.path.join(outdir, "f_%03d.png"),
         "-vf", "palettegen=stats_mode=full:max_colors=128", palette],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
         "-i", os.path.join(outdir, "f_%03d.png"), "-i", palette,
         "-lavfi", "paletteuse=dither=sierra2_4a:diff_mode=rectangle",
         "-loop", "0", gif_path],
        check=True,
    )


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assets = os.path.join(root, "docs", "assets", "gif")
    os.makedirs(assets, exist_ok=True)
    work = os.environ.get("GIF_WORK", "/tmp/gifout")
    for name, spec in SPECS.items():
        outdir = os.path.join(work, name)
        render_experiment(spec, outdir)
        gif = os.path.join(assets, f"{name}.gif")
        assemble_gif(outdir, gif)
        print(f"  {name:14s} -> {gif}  ({os.path.getsize(gif) // 1024} KB)")


if __name__ == "__main__":
    main()
