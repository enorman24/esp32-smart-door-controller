#!/usr/bin/env python3
"""Render the Smart Door task/queue architecture figure.

Drawn at exactly 7.00 in wide so it drops into a letter-size document with
0.75 in side margins at 1:1 -- no scaling, so the 7 pt label text stays 7 pt
on the page.  Coordinates below are in inches: the axes fills the figure and
the limits equal the figure size, so one data unit is one inch.

Every fact in this figure is taken from src/leader/leader.ino and
src/follower/follower.ino.  See ARCH_FIGURE_SOURCES.md for the line-by-line
mapping.

Run with --check to verify that no text overflows its box.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import logging

import matplotlib

matplotlib.use("Agg")
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.path import Path as MPath

# --------------------------------------------------------------------- style

SANS = ["Carlito", "Calibri", "Liberation Sans", "Arial", "DejaVu Sans"]
MONO = ["Liberation Mono", "DejaVu Sans Mono", "Consolas", "monospace"]

INK = "#111827"
SLATE = "#4B5563"
MUTED = "#6B7280"

NAVY = "#1B4F8C"        # FreeRTOS tasks and queues
AMBER = "#9A6410"       # hardware ISRs
TEAL = "#0F6E68"        # the inter-board I2C link
GRAY_EDGE = "#9AA3AD"   # library callbacks

FILL_TASK = "#FFFFFF"
FILL_ISR = "#FDF5E6"
FILL_CB = "#F3F4F6"
FILL_QUEUE = "#FFFFFF"
FILL_SLOT = "#DCE8F5"

PANEL_L_FC, PANEL_L_EC = "#EDF3FA", "#CBDBEC"
PANEL_F_FC, PANEL_F_EC = "#EDF6F3", "#C8DFD9"

S_TITLE = 10.5   # figure title
S_HEAD = 9.0     # panel headers
S_BOX = 8.0      # box titles
S_BODY = 7.0     # everything else, code included

PAD_X = 0.09     # horizontal padding inside a node box
LH_TITLE = 0.152
LH_BODY = 0.124

FIG_W, FIG_H = 7.00, 9.00

ROOT = Path(__file__).resolve().parent
STEM = "smart_door_arch"

# Populated by txt()/node() so --check can measure text against its box.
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


def txt(ax, x, y, s, *, size=S_BODY, color=INK, weight="normal", mono=False,
        ha="center", va="center", box=None):
    t = ax.text(
        x, y, s,
        fontsize=size, color=color, fontweight=weight,
        family=MONO if mono else SANS,
        ha=ha, va=va, zorder=6,
    )
    if box is not None:
        _CHECKS.append((t, box, s))
    return t


def panel(ax, box: Box, fc, ec):
    ax.add_patch(
        Rectangle((box.x, box.y), box.w, box.h,
                  facecolor=fc, edgecolor=ec, linewidth=0.9, zorder=0)
    )


def shell(ax, box: Box, fc, ec, lw=1.1, dashed=False, radius=0.055):
    ax.add_patch(
        FancyBboxPatch(
            (box.x, box.y), box.w, box.h,
            boxstyle=f"round,pad=0,rounding_size={radius}",
            facecolor=fc, edgecolor=ec, linewidth=lw,
            linestyle=(0, (2.6, 1.8)) if dashed else "solid",
            zorder=3,
        )
    )


def node(ax, box: Box, lines, *, accent=NAVY, fc=FILL_TASK, ec=None,
         dashed=False, lw=1.1):
    """Draw a box with a bold title line and body/code lines under it.

    `lines` is a list of (text, kind) where kind is "title", "body" or "code".
    """
    shell(ax, box, fc, ec or accent, lw=lw, dashed=dashed)
    heights = [LH_TITLE if k == "title" else LH_BODY for _, k in lines]
    total = sum(heights)
    cursor = box.cy + total / 2
    for (s, kind), h in zip(lines, heights):
        cursor -= h
        yc = cursor + h / 2
        if kind == "title":
            txt(ax, box.cx, yc, s, size=S_BOX, color=accent, weight="bold",
                box=box)
        elif kind == "code":
            txt(ax, box.cx, yc, s, size=S_BODY, color=accent, mono=True,
                box=box)
        else:
            txt(ax, box.cx, yc, s, size=S_BODY, color=SLATE, box=box)


def queue_glyph(ax, box: Box, name: str, caption: str, slots: int = 3,
                sub: str | None = None):
    """A FIFO: a titled shell with `slots` empty cells stacked inside it."""
    shell(ax, box, FILL_QUEUE, NAVY, lw=1.15)
    band_h = 0.20
    ax.plot([box.x, box.x1], [box.y1 - band_h] * 2,
            color=NAVY, lw=0.8, zorder=4)
    txt(ax, box.cx, box.y1 - band_h / 2, name, size=S_BODY, color=NAVY,
        weight="bold", mono=True,
        box=Box(box.x, box.y1 - band_h, box.w, band_h))

    inner_top = box.y1 - band_h - 0.055
    inner_bot = box.y + 0.055
    cell_h = (inner_top - inner_bot) / slots
    for i in range(slots):
        ax.add_patch(
            Rectangle((box.x + 0.10, inner_bot + i * cell_h + 0.014),
                      box.w - 0.20, cell_h - 0.028,
                      facecolor=FILL_SLOT, edgecolor=NAVY, linewidth=0.55,
                      zorder=4)
        )

    txt(ax, box.cx, box.y - 0.095, caption, size=S_BODY, color=SLATE)
    if sub:
        txt(ax, box.cx, box.y - 0.095 - LH_BODY, sub, size=S_BODY, color=MUTED)


def _inset(p, q, d):
    """Move point p by d towards q."""
    (x0, y0), (x1, y1) = p, q
    dx, dy = x1 - x0, y1 - y0
    n = (dx * dx + dy * dy) ** 0.5
    if n == 0 or n <= d:
        return p
    return x0 + dx / n * d, y0 + dy / n * d


def link(ax, pts, *, color=NAVY, lw=1.1, dashed=False, gap=0.035, head=9.0):
    """One arrow along a polyline: a single arrowhead, at the end, only."""
    pts = list(pts)
    pts[0] = _inset(pts[0], pts[1], gap)
    pts[-1] = _inset(pts[-1], pts[-2], gap)
    path = MPath(pts, [MPath.MOVETO] + [MPath.LINETO] * (len(pts) - 1))
    ax.add_patch(
        FancyArrowPatch(
            path=path, arrowstyle="-|>", mutation_scale=head,
            linewidth=lw, color=color, joinstyle="miter",
            linestyle=(0, (2.4, 1.7)) if dashed else "solid",
            zorder=2,
        )
    )


# -------------------------------------------------------------------- layout

# Leader panel
LP = Box(0.10, 4.90, 6.80, 3.58)
L_P1 = Box(0.26, 7.18, 1.84, 0.70)   # serial task
L_P2 = Box(0.26, 6.35, 1.84, 0.70)   # BLE callback
L_P3 = Box(0.26, 5.52, 1.84, 0.70)   # auto-lock timer ISR
L_Q = Box(2.75, 6.15, 1.10, 1.25)    # xSystemQueue
L_MGR = Box(4.15, 6.15, 2.55, 1.25)  # manager task
L_LCD = Box(4.15, 5.25, 1.09, 0.68)
L_TMR = Box(5.52, 5.25, 1.18, 0.68)
L_RAIL_Y = 5.08                      # timer-expiry return rail
I2C_Y = 4.58                         # inter-board link, in the gap
I2C_X = 6.82                         # leader-side drop

# Follower panel
FP = Box(0.10, 0.88, 6.80, 3.44)
F_I2C = Box(0.26, 3.14, 2.29, 0.70)  # Wire.onReceive callback
F_QI = Box(2.84, 3.14, 1.10, 0.70)   # xI2cQueue
F_PIR = Box(0.26, 2.20, 1.04, 0.70)  # PIR edge ISR
F_DEB = Box(1.42, 2.20, 1.14, 0.70)  # debounce timer ISR
F_FLAG = Box(2.84, 2.33, 1.10, 0.45)  # volatile pirState
F_CTL = Box(4.15, 2.45, 2.57, 1.39)  # controller task
F_QB = Box(2.84, 1.18, 1.10, 0.80)   # xBuzzerQueue
F_BUZ = Box(4.15, 1.23, 1.40, 0.70)  # buzzer task
F_SRV = Box(5.70, 1.23, 1.02, 0.70)  # servo

LEG = Box(0.10, 0.08, 6.80, 0.62)


def draw() -> None:
    fig = plt.figure(figsize=(FIG_W, FIG_H))
    fig.patch.set_facecolor("white")
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, FIG_W)
    ax.set_ylim(0, FIG_H)
    ax.axis("off")
    ax.set_facecolor("white")

    # ------------------------------------------------------------ title
    txt(ax, FIG_W / 2, 8.80, "ESP32 Smart Door — FreeRTOS task and queue architecture",
        size=S_TITLE, color=INK, weight="bold")
    txt(ax, FIG_W / 2, 8.62,
        "Two ESP32-S3 boards. Every ISR stays short: it posts to a queue or sets one flag, and returns.",
        size=S_BODY, color=SLATE)

    # ----------------------------------------------------------- leader
    panel(ax, LP, PANEL_L_FC, PANEL_L_EC)
    txt(ax, LP.cx, 8.25, "LEADER  ·  display and authentication",
        size=S_HEAD, color=NAVY, weight="bold")
    txt(ax, LP.cx, 8.07,
        "2 tasks (priority 1)   ·   1 queue   ·   1 hardware ISR   ·   loop() empty",
        size=S_BODY, color=SLATE)

    node(ax, L_P1, [
        ("Serial task", "title"),
        ("taskSerialInput", "code"),
        ("core 0 · polls Serial @ 20 ms", "body"),
        ("xQueueSend(.., 10 ticks)", "code"),
    ], accent=NAVY, fc=FILL_TASK)

    node(ax, L_P2, [
        ("BLE write callback", "title"),
        ("MyCallbacks::onWrite", "code"),
        ("runs in BLE host task", "body"),
        ("xQueueSend(.., no wait)", "code"),
    ], accent=SLATE, fc=FILL_CB, ec=GRAY_EDGE)

    node(ax, L_P3, [
        ("Auto-lock timer ISR", "title"),
        ("onDoorTimerExpire", "code"),
        ("IRAM_ATTR · one-shot, 20 s", "body"),
        ("xQueueSendFromISR + yield", "code"),
    ], accent=AMBER, fc=FILL_ISR)

    queue_glyph(ax, L_Q, "xSystemQueue", "10 × MessageForQueue",
                slots=4, sub="{ text[20], source tag }")

    node(ax, L_MGR, [
        ("Manager task", "title"),
        ("taskSystemManager · core 1", "code"),
        ("xQueueReceive(portMAX_DELAY)", "code"),
        ("blocks until a message arrives", "body"),
        ("S_SERIAL / S_BLE → strcmp vs \"12345\"", "body"),
        ("   ok → LCD, I²C 1, start 20 s timer", "body"),
        ("   bad → error, block 3 s, show LOCKED", "body"),
        ("S_LOCK_TIMER → I²C 0, LCD, stop timer", "body"),
    ], accent=NAVY, fc=FILL_TASK)

    node(ax, L_LCD, [
        ("LCD 16×2", "title"),
        ("0x27", "code"),
        ("same I²C bus", "body"),
    ], accent=MUTED, fc=FILL_CB, ec=GRAY_EDGE)

    node(ax, L_TMR, [
        ("Auto-lock timer", "title"),
        ("hw timer, 1 MHz", "code"),
        ("20 s one-shot", "body"),
    ], accent=MUTED, fc=FILL_CB, ec=GRAY_EDGE)

    # leader edges: three producers fan into one queue
    for src in (L_P1, L_P2, L_P3):
        link(ax, [src.e(), L_Q.w_()], color=NAVY, lw=1.15)
    link(ax, [L_Q.e(), L_MGR.w_()], color=NAVY, lw=1.15)
    link(ax, [L_MGR.s(0.21), L_LCD.n()], color=MUTED, lw=1.0)
    link(ax, [L_MGR.s(0.77), L_TMR.n()], color=MUTED, lw=1.0)

    # the auto-lock loop closes: manager arms the timer, the timer's ISR
    # posts back into the same queue
    link(ax, [L_TMR.s(), (L_TMR.cx, L_RAIL_Y), (L_P3.cx, L_RAIL_Y), L_P3.s()],
         color=AMBER, lw=1.0)
    txt(ax, 3.55, L_RAIL_Y + 0.10, "20 s elapsed", size=S_BODY, color=AMBER)

    # ------------------------------------------------ inter-board I2C link
    link(ax, [L_MGR.e(), (I2C_X, L_MGR.cy), (I2C_X, I2C_Y),
              (F_I2C.cx, I2C_Y), F_I2C.n()], color=TEAL, lw=1.5)
    txt(ax, 4.05, I2C_Y + 0.24,
        "I²C  ·  leader is master, follower is slave 0x08",
        size=S_BODY, color=TEAL, weight="bold")
    txt(ax, 4.05, I2C_Y + 0.11,
        "one byte per command:  1 = unlock,  0 = lock",
        size=S_BODY, color=TEAL)

    # --------------------------------------------------------- follower
    panel(ax, FP, PANEL_F_FC, PANEL_F_EC)
    txt(ax, FP.cx, 4.10, "FOLLOWER  ·  sensing and actuation",
        size=S_HEAD, color=TEAL, weight="bold")
    txt(ax, FP.cx, 3.93,
        "2 tasks (priority 1)   ·   2 queues   ·   2 hardware ISRs   ·   loop() empty",
        size=S_BODY, color=SLATE)

    node(ax, F_I2C, [
        ("I²C receive callback", "title"),
        ("Wire.onReceive", "code"),
        ("xQueueSendFromISR(&command)", "code"),
    ], accent=SLATE, fc=FILL_CB, ec=GRAY_EDGE)

    queue_glyph(ax, F_QI, "xI2cQueue", "10 × int", slots=3)

    node(ax, F_PIR, [
        ("PIR edge ISR", "title"),
        ("onPIRChange", "code"),
        ("GPIO 4, CHANGE", "body"),
        ("arms 50 ms timer", "body"),
    ], accent=AMBER, fc=FILL_ISR)

    node(ax, F_DEB, [
        ("Debounce ISR", "title"),
        ("onTimerDebounce", "code"),
        ("samples GPIO 4", "body"),
        ("into pirState", "body"),
    ], accent=AMBER, fc=FILL_ISR)

    node(ax, F_FLAG, [
        ("pirState", "title"),
        ("volatile bool", "code"),
    ], accent=SLATE, fc=FILL_CB, ec=SLATE, dashed=True, lw=1.0)

    node(ax, F_CTL, [
        ("Controller task", "title"),
        ("TaskController · core 0", "code"),
        ("never blocks: polls the queue with a", "body"),
        ("0-tick wait, then acts on pirState,", "body"),
        ("every 8 ms", "body"),
        ("unlocked + motion → servo 0°, stays", "body"),
        ("open until the next lock command", "body"),
        ("locked → servo 180°, and motion posts", "body"),
        ("one alarm per motion episode", "body"),
    ], accent=TEAL, fc=FILL_TASK)

    queue_glyph(ax, F_QB, "xBuzzerQueue", "5 × int", slots=3)

    node(ax, F_BUZ, [
        ("Buzzer task", "title"),
        ("TaskBuzzer · core 1", "code"),
        ("blocks on the queue", "body"),
        ("GPIO 6: 500 Hz, 3 s", "body"),
    ], accent=TEAL, fc=FILL_TASK)

    node(ax, F_SRV, [
        ("Servo", "title"),
        ("GPIO 5", "code"),
        ("0° = open", "body"),
        ("180° = closed", "body"),
    ], accent=MUTED, fc=FILL_CB, ec=GRAY_EDGE)

    # follower edges
    link(ax, [F_I2C.e(), F_QI.w_()], color=NAVY, lw=1.15)
    link(ax, [F_QI.e(), (F_CTL.x, F_QI.cy)], color=NAVY, lw=1.15)
    link(ax, [F_PIR.e(), F_DEB.w_()], color=AMBER, lw=1.0)
    link(ax, [F_DEB.e(), F_FLAG.w_()], color=SLATE, lw=1.0, dashed=True)
    link(ax, [F_FLAG.e(), (F_CTL.x, F_FLAG.cy)], color=SLATE, lw=1.0,
         dashed=True)
    link(ax, [F_CTL.s(0.10), (F_CTL.x + 0.257, 2.20), (F_QB.cx, 2.20),
              F_QB.n()], color=NAVY, lw=1.15)
    link(ax, [F_QB.e(), F_BUZ.w_()], color=NAVY, lw=1.15)
    link(ax, [F_CTL.s(0.80), F_SRV.n()], color=MUTED, lw=1.0)

    # --------------------------------------------------------- legend
    panel(ax, LEG, "#FAFBFC", "#DDE2E8")
    row1, row2 = LEG.y + 0.42, LEG.y + 0.15
    sw, sh = 0.20, 0.125

    def swatch(x, y, fc, ec, dashed=False):
        ax.add_patch(
            FancyBboxPatch((x, y - sh / 2), sw, sh,
                           boxstyle="round,pad=0,rounding_size=0.03",
                           facecolor=fc, edgecolor=ec, linewidth=1.0,
                           linestyle=(0, (2.0, 1.4)) if dashed else "solid",
                           zorder=4)
        )

    def rule(x, y, color, dashed=False, lw=1.15):
        link(ax, [(x, y), (x + sw + 0.04, y)], color=color, lw=lw,
             dashed=dashed, gap=0.0, head=8.0)

    cols = (0.30, 2.55, 4.80)
    swatch(cols[0], row1, FILL_TASK, NAVY)
    txt(ax, cols[0] + sw + 0.10, row1, "FreeRTOS task", ha="left", color=INK)
    swatch(cols[1], row1, FILL_ISR, AMBER)
    txt(ax, cols[1] + sw + 0.10, row1, "hardware ISR (IRAM_ATTR)", ha="left",
        color=INK)
    swatch(cols[2], row1, FILL_CB, GRAY_EDGE)
    txt(ax, cols[2] + sw + 0.10, row1, "library callback (task context)",
        ha="left", color=INK)

    rule(cols[0], row2, NAVY)
    txt(ax, cols[0] + sw + 0.10, row2, "FreeRTOS queue", ha="left", color=INK)
    rule(cols[1], row2, SLATE, dashed=True, lw=1.0)
    txt(ax, cols[1] + sw + 0.10, row2, "shared volatile variable", ha="left",
        color=INK)
    rule(cols[2], row2, MUTED, lw=1.0)
    txt(ax, cols[2] + sw + 0.10, row2, "direct peripheral access", ha="left",
        color=INK)

    return fig


def check(fig) -> int:
    """Report any text that spills outside the box it belongs to."""
    fig.canvas.draw()
    inv = fig.dpi_scale_trans.inverted()
    bad = 0
    for artist, box, s in _CHECKS:
        bb = artist.get_window_extent(fig.canvas.get_renderer()).transformed(inv)
        over_x = max(box.x - bb.x0, bb.x1 - box.x1)
        over_y = max(box.y - bb.y0, bb.y1 - box.y1)
        if over_x > -PAD_X:
            bad += 1
            print(f"  WIDE  {over_x + PAD_X:+.3f}in  {s!r}")
        if over_y > -0.012:
            bad += 1
            print(f"  TALL  {over_y:+.3f}in  {s!r}")
    print(f"{len(_CHECKS)} boxed strings checked, {bad} problem(s)")
    return bad


def main() -> int:
    fig = draw()
    rc = 0
    if "--check" in sys.argv:
        rc = 1 if check(fig) else 0
    for ext, kw in (("png", {"dpi": 400}), ("svg", {}), ("pdf", {})):
        out = ROOT / f"{STEM}.{ext}"
        fig.savefig(out, format=ext, facecolor="white", **kw)
        print(f"wrote {out}")
    plt.close(fig)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
