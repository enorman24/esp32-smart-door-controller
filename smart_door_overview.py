#!/usr/bin/env python3
"""Render the Smart Door overview figure.

A high-level picture of what the system does: no task names, no queue names,
no API calls.  Drawn at exactly 7.00 x 3.94 in, so it drops into a letter-size
document with 0.75 in side margins at 1:1 and takes up under half a page.

Run with --check to verify that no text overflows its box.
"""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.path import Path as MPath

# --------------------------------------------------------------------- style

SANS = ["Carlito", "Calibri", "Liberation Sans", "Arial", "DejaVu Sans"]

INK = "#111827"
SLATE = "#4B5563"
NAVY = "#1B4F8C"
TEAL = "#0F6E68"

PANEL_L_FC, PANEL_L_EC = "#EDF3FA", "#CBDBEC"
PANEL_F_FC, PANEL_F_EC = "#EDF6F3", "#C8DFD9"

S_TITLE = 11.0
S_HEAD = 9.5
S_BOX = 8.5
S_BODY = 7.5

PAD_X = 0.09
LH_TITLE = 0.160
LH_BODY = 0.135

FIG_W, FIG_H = 7.00, 3.94

ROOT = Path(__file__).resolve().parent
STEM = "smart_door_overview"

_CHECKS: list[tuple] = []


@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        return self.y + self.h / 2

    @property
    def x1(self) -> float:
        return self.x + self.w

    @property
    def y1(self) -> float:
        return self.y + self.h

    def n(self, t: float = 0.5) -> tuple[float, float]:
        return self.x + self.w * t, self.y1

    def s(self, t: float = 0.5) -> tuple[float, float]:
        return self.x + self.w * t, self.y

    def e(self, t: float = 0.5) -> tuple[float, float]:
        return self.x1, self.y + self.h * t

    def w_(self, t: float = 0.5) -> tuple[float, float]:
        return self.x, self.y + self.h * t


# ---------------------------------------------------------------- primitives


def txt(ax, x, y, s, *, size=S_BODY, color=INK, weight="normal",
        ha="center", va="center", box=None):
    t = ax.text(x, y, s, fontsize=size, color=color, fontweight=weight,
                family=SANS, ha=ha, va=va, zorder=6)
    if box is not None:
        _CHECKS.append((t, box, s))
    return t


def panel(ax, box: Box, fc, ec):
    ax.add_patch(Rectangle((box.x, box.y), box.w, box.h, facecolor=fc,
                           edgecolor=ec, linewidth=0.9, zorder=0))


def node(ax, box: Box, lines, *, accent=NAVY):
    """A white box: bold title, then plain-language body lines."""
    ax.add_patch(
        FancyBboxPatch((box.x, box.y), box.w, box.h,
                       boxstyle="round,pad=0,rounding_size=0.055",
                       facecolor="#FFFFFF", edgecolor=accent, linewidth=1.15,
                       zorder=3)
    )
    heights = [LH_TITLE if k == "title" else LH_BODY for _, k in lines]
    cursor = box.cy + sum(heights) / 2
    for (s, kind), h in zip(lines, heights):
        cursor -= h
        if kind == "title":
            txt(ax, box.cx, cursor + h / 2, s, size=S_BOX, color=accent,
                weight="bold", box=box)
        else:
            txt(ax, box.cx, cursor + h / 2, s, size=S_BODY, color=SLATE,
                box=box)


def _inset(p, q, d):
    (x0, y0), (x1, y1) = p, q
    dx, dy = x1 - x0, y1 - y0
    n = (dx * dx + dy * dy) ** 0.5
    if n == 0 or n <= d:
        return p
    return x0 + dx / n * d, y0 + dy / n * d


def link(ax, pts, *, color=NAVY, lw=1.2, gap=0.035, head=10.0):
    """One arrow along a polyline: a single arrowhead, at the end, only."""
    pts = list(pts)
    pts[0] = _inset(pts[0], pts[1], gap)
    pts[-1] = _inset(pts[-1], pts[-2], gap)
    ax.add_patch(
        FancyArrowPatch(
            path=MPath(pts, [MPath.MOVETO] + [MPath.LINETO] * (len(pts) - 1)),
            arrowstyle="-|>", mutation_scale=head, linewidth=lw, color=color,
            joinstyle="miter", zorder=2,
        )
    )


# -------------------------------------------------------------------- layout

LP = Box(0.10, 0.22, 2.70, 3.18)   # leader panel
FP = Box(4.10, 0.22, 2.80, 3.18)   # follower panel

L1 = Box(0.28, 2.24, 2.34, 0.60)
L2 = Box(0.28, 1.39, 2.34, 0.60)
L3 = Box(0.28, 0.44, 2.34, 0.75)

F1 = Box(4.28, 2.24, 2.44, 0.60)
F2 = Box(4.28, 1.39, 2.44, 0.60)
F3 = Box(4.28, 0.44, 1.17, 0.75)
F4 = Box(5.55, 0.44, 1.17, 0.75)

CHAN_X = 3.15   # where the inter-board link turns


def draw():
    fig = plt.figure(figsize=(FIG_W, FIG_H))
    fig.patch.set_facecolor("white")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, FIG_W)
    ax.set_ylim(0, FIG_H)
    ax.axis("off")

    txt(ax, FIG_W / 2, 3.74, "ESP32 Smart Door — how the two boards split the work",
        size=S_TITLE, color=INK, weight="bold")
    txt(ax, FIG_W / 2, 3.55,
        "One board takes the password and drives the display. The other watches for motion and moves the door.",
        size=S_BODY, color=SLATE)

    # ----------------------------------------------------------- leader
    panel(ax, LP, PANEL_L_FC, PANEL_L_EC)
    txt(ax, LP.cx, 3.20, "LEADER BOARD", size=S_HEAD, color=NAVY, weight="bold")
    txt(ax, LP.cx, 3.02, "password and display", size=S_BODY, color=SLATE)

    node(ax, L1, [("Password entered", "title"),
                  ("over USB serial or Bluetooth", "body")], accent=NAVY)
    node(ax, L2, [("Password checked", "title"),
                  ("wrong → the display shows an error", "body"),
                  ("and the door stays locked", "body")], accent=NAVY)
    node(ax, L3, [("Door unlocked", "title"),
                  ("the display shows Unlocked, and", "body"),
                  ("it re-locks itself 20 seconds later", "body")], accent=NAVY)

    link(ax, [L1.s(), L2.n()], color=NAVY)
    link(ax, [L2.s(), L3.n()], color=NAVY)

    # --------------------------------------------------------- follower
    panel(ax, FP, PANEL_F_FC, PANEL_F_EC)
    txt(ax, FP.cx, 3.20, "FOLLOWER BOARD", size=S_HEAD, color=TEAL,
        weight="bold")
    txt(ax, FP.cx, 3.02, "motion sensor, motor, alarm", size=S_BODY,
        color=SLATE)

    node(ax, F1, [("Motion at the door", "title"),
                  ("an infrared sensor watches the doorway", "body")],
         accent=TEAL)
    node(ax, F2, [("Is the door unlocked?", "title")], accent=TEAL)
    node(ax, F3, [("Unlocked", "title"),
                  ("the motor swings", "body"),
                  ("the door open", "body")], accent=TEAL)
    node(ax, F4, [("Locked", "title"),
                  ("the buzzer sounds", "body"),
                  ("an alarm", "body")], accent=TEAL)

    link(ax, [F1.s(), F2.n()], color=TEAL)
    link(ax, [F2.s(0.25), F3.n()], color=TEAL)
    link(ax, [F2.s(0.76), F4.n()], color=TEAL)

    # ------------------------------------------------- link between boards
    link(ax, [L3.e(), (CHAN_X, L3.cy), (CHAN_X, F2.cy), F2.w_()],
         color=TEAL, lw=1.6)
    txt(ax, 3.66, F2.cy + 0.25, "unlock / lock", size=S_BODY, color=TEAL,
        weight="bold")
    txt(ax, 3.66, F2.cy + 0.12, "over I²C", size=S_BODY, color=TEAL)

    return fig


def check(fig) -> int:
    fig.canvas.draw()
    inv = fig.dpi_scale_trans.inverted()
    bad = 0
    for artist, box, s in _CHECKS:
        bb = artist.get_window_extent(fig.canvas.get_renderer()).transformed(inv)
        over_x = max(box.x - bb.x0, bb.x1 - box.x1)
        over_y = max(box.y - bb.y0, bb.y1 - box.y1)
        if over_x > -PAD_X:
            print(f"  WIDE  {over_x + PAD_X:+.3f}in  {s!r}")
            bad += 1
        if over_y > -0.012:
            print(f"  TALL  {over_y:+.3f}in  {s!r}")
            bad += 1
    print(f"{len(_CHECKS)} boxed strings checked, {bad} problem(s)")
    return bad


def main() -> int:
    fig = draw()
    rc = 1 if ("--check" in sys.argv and check(fig)) else 0
    for ext, kw in (("png", {"dpi": 400}), ("svg", {}), ("pdf", {})):
        out = ROOT / f"{STEM}.{ext}"
        fig.savefig(out, format=ext, facecolor="white", **kw)
        print(f"wrote {out}")
    plt.close(fig)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
