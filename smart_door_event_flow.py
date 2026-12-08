#!/usr/bin/env python3
"""Render the Smart Door event-flow figure (SVG + PNG)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle


NAVY = "#0054A6"
INK = "#0B1F33"
SLATE = "#585E64"
BOX = "#FFFFFF"
LOCKED = "#2C333A"
UNLOCK = "#0D6E6A"
ALARM = "#B33A2B"
DECISION = "#9A6B12"
WRONG = "#8A3B32"
MUTED = "#6B7280"

ROOT = Path(__file__).resolve().parent
OUT_SVG = ROOT / "smart_door_event_flow.svg"
OUT_PNG = ROOT / "smart_door_event_flow.png"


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
    def n(self) -> tuple[float, float]:
        return self.cx, self.y + self.h

    @property
    def s(self) -> tuple[float, float]:
        return self.cx, self.y

    @property
    def e(self) -> tuple[float, float]:
        return self.x + self.w, self.cy

    @property
    def wpt(self) -> tuple[float, float]:
        return self.x, self.cy


def rounded(ax, box: Box, fc, ec, lw=1.2, radius=0.11):
    ax.add_patch(
        FancyBboxPatch(
            (box.x, box.y),
            box.w,
            box.h,
            boxstyle=f"round,pad=0.01,rounding_size={radius}",
            facecolor=fc,
            edgecolor=ec,
            linewidth=lw,
            zorder=3,
        )
    )


def diamond(ax, box: Box, fc, ec):
    ax.add_patch(
        Polygon(
            [
                (box.cx, box.y + box.h),
                (box.x + box.w, box.cy),
                (box.cx, box.y),
                (box.x, box.cy),
            ],
            closed=True,
            facecolor=fc,
            edgecolor=ec,
            linewidth=1.2,
            zorder=3,
        )
    )


def txt(ax, x, y, s, *, size=9.0, color=INK, weight="normal", ha="center", va="center"):
    ax.text(
        x,
        y,
        s,
        fontsize=size,
        color=color,
        fontweight=weight,
        ha=ha,
        va=va,
        family="sans-serif",
        linespacing=1.28,
        zorder=5,
    )


def arrow(ax, p1, p2, color=INK, lw=1.15, rad=0.0, shrinkA=3.0, shrinkB=3.0):
    ax.add_patch(
        FancyArrowPatch(
            p1,
            p2,
            arrowstyle="-|>",
            mutation_scale=11,
            linewidth=lw,
            color=color,
            connectionstyle=f"arc3,rad={rad}",
            shrinkA=shrinkA,
            shrinkB=shrinkB,
            zorder=2,
        )
    )


def state_box(ax, box: Box, title: str, subtitle: str, accent: str):
    rounded(ax, box, BOX, accent, lw=1.35, radius=0.13)
    ax.add_patch(
        Rectangle(
            (box.x, box.y + 0.05),
            0.08,
            box.h - 0.10,
            facecolor=accent,
            edgecolor="none",
            zorder=4,
        )
    )
    txt(ax, box.cx + 0.04, box.cy + 0.12, title, size=10.0, color=accent, weight="bold")
    txt(ax, box.cx + 0.04, box.cy - 0.16, subtitle, size=7.5, color=SLATE)


def action(ax, box: Box, lines: str, ec, fc=BOX):
    rounded(ax, box, fc, ec, lw=1.15)
    txt(ax, box.cx, box.cy, lines, size=8.5, color=INK)


def decide(ax, box: Box, title: str):
    diamond(ax, box, "#FFF8E8", DECISION)
    txt(ax, box.cx, box.cy, title, size=8.6, color=DECISION, weight="bold")


def pill(ax, box: Box, s: str):
    rounded(ax, box, "#E7F0FA", NAVY, lw=1.05, radius=0.24)
    txt(ax, box.cx, box.cy, s, size=8.0, color=NAVY, weight="bold")


def draw() -> None:
    fig_w, fig_h = 16.4, 8.20
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_xlim(0, fig_w)
    ax.set_ylim(0, fig_h)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    ax.add_patch(
        Rectangle((0.30, 0.28), 7.68, 7.52, facecolor="#E8F1F8", edgecolor="#C5D6E6", lw=1.0, zorder=0)
    )
    ax.add_patch(
        Rectangle((8.42, 0.28), 7.68, 7.52, facecolor="#E7F3F1", edgecolor="#C3D9D5", lw=1.0, zorder=0)
    )
    txt(ax, 4.14, 7.58, "LEADER  —  Display / Authentication", size=10.3, color=NAVY, weight="bold")
    txt(ax, 12.26, 7.58, "FOLLOWER  —  Sensor / Door Control", size=10.3, color=UNLOCK, weight="bold")
    txt(ax, 4.14, 7.33, "UART, Bluetooth, Display, auto-lock timer", size=7.5, color=SLATE)
    txt(ax, 12.26, 7.33, "Motion sensor, door, buzzer", size=7.5, color=SLATE)

    # Leader
    L_idle = Box(2.36, 6.45, 3.56, 0.66)
    L_pwd = Box(2.22, 5.50, 3.84, 0.60)
    L_dec = Box(3.22, 4.22, 1.84, 0.92)
    L_wrong = Box(0.68, 4.30, 2.28, 0.76)
    L_unlock = Box(5.22, 4.30, 2.52, 0.76)
    L_i2c1 = Box(5.42, 3.12, 2.12, 0.44)
    L_timer = Box(2.36, 1.88, 3.56, 0.66)
    L_i2c0 = Box(5.42, 0.82, 2.12, 0.44)

    # Follower
    F_armed = Box(10.50, 6.45, 3.56, 0.66)
    F_pir = Box(10.36, 5.50, 3.84, 0.60)
    F_dec_l = Box(10.70, 4.22, 1.84, 0.92)
    F_alarm = Box(13.20, 4.30, 2.62, 0.76)
    F_unl = Box(10.50, 3.00, 3.56, 0.66)
    F_dec_u = Box(10.70, 1.68, 1.84, 0.92)
    F_open = Box(13.20, 1.74, 2.62, 0.80)
    F_close = Box(10.36, 0.72, 3.84, 0.60)

    state_box(ax, L_idle, "LOCKED", "door closed  ·  Display: LOCKED", LOCKED)
    action(ax, L_pwd, "Password over UART or Bluetooth", NAVY)
    decide(ax, L_dec, "Correct?")
    action(ax, L_wrong, "Display: Wrong Password\nwait 3 s, stay locked", WRONG, "#FBF3F2")
    action(ax, L_unlock, "Display: Unlocked\nstart 20 s timer", UNLOCK, "#EEF7F6")
    pill(ax, L_i2c1, "I²C  →  byte 1")
    action(ax, L_timer, "20 s hardware timer expires", NAVY)
    pill(ax, L_i2c0, "I²C  →  byte 0")

    state_box(ax, F_armed, "ARMED", "door closed  ·  listening", LOCKED)
    action(ax, F_pir, "Motion-sensor edge  →  50 ms debounce", NAVY)
    decide(ax, F_dec_l, "Motion?")
    action(ax, F_alarm, "Buzzer 500 Hz, 3 s\ndoor stays closed", ALARM, "#FBEDEC")
    state_box(ax, F_unl, "UNLOCKED", "waiting for motion or lock", UNLOCK)
    decide(ax, F_dec_u, "Motion?")
    action(ax, F_open, "Open door\nno alarm", UNLOCK, "#EEF7F6")
    action(ax, F_close, "Close door if open\nreturn to ARMED", LOCKED)

    # Leader vertical spine
    arrow(ax, L_idle.s, L_pwd.n)
    arrow(ax, L_pwd.s, L_dec.n)
    arrow(ax, L_dec.wpt, L_wrong.e, color=WRONG, shrinkA=1.5, shrinkB=2.5)
    txt(ax, (L_dec.x + L_wrong.x + L_wrong.w) / 2, L_dec.cy + 0.16, "no", size=7.3, color=WRONG)
    arrow(ax, L_dec.e, L_unlock.wpt, color=UNLOCK, shrinkA=1.5, shrinkB=2.5)
    txt(ax, (L_dec.x + L_dec.w + L_unlock.x) / 2, L_dec.cy + 0.16, "yes", size=7.3, color=UNLOCK)
    arrow(ax, L_unlock.s, L_i2c1.n, color=NAVY)

    # Shared left return rail: wrong-password retry and auto-relock both restore LOCKED
    rail = 0.46
    arrow(ax, L_wrong.wpt, (rail, L_wrong.cy), color=WRONG, shrinkB=0)
    arrow(ax, (rail, L_wrong.cy), (rail, L_idle.cy), color=WRONG, shrinkA=0, shrinkB=0)
    arrow(ax, (rail, L_idle.cy), L_idle.wpt, color=WRONG, shrinkA=0)
    txt(ax, rail - 0.14, 5.58, "retry", size=7.1, color=WRONG, ha="right")

    # Timer is armed by unlock; expiry is a later event on the same board
    arrow(
        ax,
        (L_unlock.x + 0.18, L_unlock.y),
        (L_timer.x + L_timer.w * 0.78, L_timer.n[1]),
        color=MUTED,
        rad=0.18,
        shrinkA=2,
        shrinkB=2,
    )
    txt(ax, 3.85, 3.22, "timer running", size=7.0, color=MUTED)
    arrow(ax, L_timer.s, (L_timer.cx, L_i2c0.cy), color=NAVY, shrinkB=0)
    arrow(ax, (L_timer.cx, L_i2c0.cy), L_i2c0.wpt, color=NAVY, shrinkA=0)

    arrow(ax, L_i2c0.wpt, (rail, L_i2c0.cy), color=LOCKED, shrinkB=0)
    arrow(ax, (rail, L_i2c0.cy), (rail, L_wrong.cy), color=LOCKED, shrinkA=0, shrinkB=0)
    txt(ax, rail - 0.14, 2.35, "relock", size=7.1, color=LOCKED, ha="right")

    # Follower armed path
    arrow(ax, F_armed.s, F_pir.n)
    arrow(ax, F_pir.s, F_dec_l.n)
    arrow(ax, F_dec_l.e, F_alarm.wpt, color=ALARM, shrinkA=1.5, shrinkB=2.5)
    txt(ax, (F_dec_l.x + F_dec_l.w + F_alarm.x) / 2, F_dec_l.cy + 0.16, "yes, locked", size=7.1, color=ALARM)
    txt(ax, F_dec_l.x - 0.10, F_dec_l.cy, "no — stay\narmed", size=7.0, color=MUTED, ha="right")

    arrow(ax, F_unl.s, F_dec_u.n, color=UNLOCK)
    arrow(ax, F_dec_u.e, F_open.wpt, color=UNLOCK, shrinkA=1.5, shrinkB=2.5)
    txt(ax, (F_dec_u.x + F_dec_u.w + F_open.x) / 2, F_dec_u.cy + 0.16, "yes", size=7.3, color=UNLOCK)
    txt(ax, F_dec_u.x - 0.10, F_dec_u.cy, "no — stay\nunlocked", size=7.0, color=MUTED, ha="right")

    # I²C crossings (aligned on the unlock / lock rails)
    arrow(ax, L_i2c1.e, F_unl.wpt, color=NAVY, lw=1.4, shrinkA=2, shrinkB=2)
    txt(ax, 8.14, L_i2c1.cy + 0.18, "unlock", size=7.4, color=NAVY)
    arrow(ax, L_i2c0.e, F_close.wpt, color=NAVY, lw=1.4, shrinkA=2, shrinkB=2)
    txt(ax, 8.14, L_i2c0.cy + 0.18, "lock", size=7.4, color=NAVY)

    # Follower relock rail (right)
    rx_f = 15.78
    arrow(ax, F_close.e, (rx_f, F_close.cy), color=LOCKED, shrinkB=0)
    arrow(ax, (rx_f, F_close.cy), (rx_f, F_armed.cy), color=LOCKED, shrinkA=0, shrinkB=0)
    arrow(ax, (rx_f, F_armed.cy), F_armed.e, color=LOCKED, shrinkA=0)
    txt(ax, rx_f + 0.14, 3.60, "relock", size=7.1, color=LOCKED, ha="left")

    fig.savefig(OUT_SVG, format="svg", bbox_inches="tight", pad_inches=0.18, facecolor="white")
    fig.savefig(OUT_PNG, format="png", dpi=300, bbox_inches="tight", pad_inches=0.18, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    draw()
    print(f"wrote {OUT_SVG}")
    print(f"wrote {OUT_PNG}")
