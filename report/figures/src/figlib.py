"""Small diagram toolkit used to redraw the report figures.

Conventions: units are centimetres, y grows downwards, Times New Roman 10 pt, black 0.8 pt
lines, white background, light gray fill (#F2F2F2) at most. Every figure is drawn at the size
it is inserted (width <= 16 cm), so 10 pt text is 10 pt on the page.  Output: PNG 300 dpi + SVG
(text kept as text).
"""
from __future__ import annotations

import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon, Rectangle
from matplotlib.textpath import TextPath

FONT_DIR = "/mnt/c/Windows/Fonts"
for f in ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"):
    p = os.path.join(FONT_DIR, f)
    if os.path.exists(p):
        fm.fontManager.addfont(p)

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["pdf.fonttype"] = 42

FS = 10  # pt
LW = 0.8
GRAY = "#F2F2F2"
LINE_H = 0.46  # cm per text line at 10 pt
CM = 2.54
_FP = fm.FontProperties(family="Times New Roman", size=FS)
_FPB = fm.FontProperties(family="Times New Roman", size=FS, weight="bold")


import functools


@functools.lru_cache(maxsize=None)
def text_w(s: str, bold=False) -> float:
    """Width of one line in cm."""
    if not s:
        return 0.0
    tp = TextPath((0, 0), s, size=FS, prop=_FPB if bold else _FP)
    return tp.get_extents().width / 72 * CM


def _greedy(words, lim, bold):
    out, line = [], ""
    for word in words:
        t = (line + " " + word).strip()
        if text_w(t, bold) <= lim or not line:
            line = t
        else:
            out.append(line)
            line = word
    out.append(line)
    return out


def wrap(s: str, maxw: float, bold=False) -> str:
    """Greedy wrap, then tighten the limit so that lines are balanced (no lone last word)."""
    res = []
    for para in s.split("\n"):
        words = para.split(" ")
        k = len(_greedy(words, maxw, bold))
        best = _greedy(words, maxw, bold)
        if k > 1:
            lim = maxw
            while lim > maxw * 0.45:
                lim -= 0.1
                cand = _greedy(words, lim, bold)
                if len(cand) == k:
                    best = cand
                else:
                    break
        res.extend(best)
    return "\n".join(res)


def nlines(s: str) -> int:
    return s.count("\n") + 1


def maxline(s: str, bold=False) -> float:
    return max(text_w(x, bold) for x in s.split("\n"))


class Node:
    def __init__(self, kind, cx, cy, w, h, text):
        self.kind, self.cx, self.cy, self.w, self.h, self.text = kind, cx, cy, w, h, text

    def a(self, side, off=0.0):
        cx, cy, w, h = self.cx, self.cy, self.w, self.h
        if side == "t":
            return (cx + off, cy - h / 2)
        if side == "b":
            return (cx + off, cy + h / 2)
        if side == "l":
            return (cx - w / 2, cy + off)
        if side == "r":
            return (cx + w / 2, cy + off)
        raise ValueError(side)

    @property
    def x0(self):
        return self.cx - self.w / 2

    @property
    def x1(self):
        return self.cx + self.w / 2

    @property
    def y0(self):
        return self.cy - self.h / 2

    @property
    def y1(self):
        return self.cy + self.h / 2


class Canvas:
    def __init__(self, w_cm, h_cm):
        assert w_cm <= 16.0 + 1e-6, w_cm
        self.W, self.H = w_cm, h_cm
        self.fig = plt.figure(figsize=(w_cm / CM, h_cm / CM), dpi=300)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, w_cm)
        self.ax.set_ylim(h_cm, 0)
        self.ax.axis("off")
        self.z = 2

    # ---- text -------------------------------------------------------------
    def txt(self, x, y, s, ha="center", va="center", bold=False, italic=False, bg=False, z=6):
        kw = {}
        if bg:
            kw["bbox"] = dict(facecolor="white", edgecolor="none", pad=0.6)
        return self.ax.text(
            x,
            y,
            s,
            ha=ha,
            va=va,
            fontsize=FS,
            fontweight="bold" if bold else "normal",
            fontstyle="italic" if italic else "normal",
            linespacing=1.12,
            zorder=z,
            **kw,
        )

    # ---- nodes ------------------------------------------------------------
    def box(self, cx, cy, text, w=None, h=None, fill=True, maxw=5.0, rounded=False, bold=False, pad=0.5):
        text = wrap(text, maxw - pad, bold)
        w = w or max(maxline(text, bold) + pad, 1.2)
        h = h or max(nlines(text) * LINE_H + 0.34, 0.9)
        if rounded:
            p = FancyBboxPatch(
                (cx - w / 2, cy - h / 2),
                w,
                h,
                boxstyle="round,pad=0,rounding_size=%f" % min(0.45, h / 2),
                fc=GRAY if fill else "white",
                ec="black",
                lw=LW,
                zorder=3,
            )
        else:
            p = Rectangle((cx - w / 2, cy - h / 2), w, h, fc=GRAY if fill else "white", ec="black", lw=LW, zorder=3)
        self.ax.add_patch(p)
        self.txt(cx, cy, text, bold=bold)
        return Node("box", cx, cy, w, h, text)

    def term(self, cx, cy, text, **kw):
        return self.box(cx, cy, text, rounded=True, **kw)

    def diamond(self, cx, cy, text, w=None, h=None, maxw=4.2):
        text = wrap(text, maxw)
        tw = maxline(text)
        w = w or tw * 1.45 + 0.9
        h = h or max(nlines(text) * LINE_H * 1.7 + 0.5, 1.5)
        self.ax.add_patch(
            Polygon([(cx, cy - h / 2), (cx + w / 2, cy), (cx, cy + h / 2), (cx - w / 2, cy)], fc="white", ec="black", lw=LW, zorder=3)
        )
        self.txt(cx, cy, text)
        return Node("diamond", cx, cy, w, h, text)

    def cylinder(self, cx, cy, text, w=None, h=None, maxw=3.4):
        text = wrap(text, maxw)
        w = w or max(maxline(text) + 0.5, 1.8)
        h = h or max(nlines(text) * LINE_H + 0.8, 1.5)
        ry = 0.22
        self.ax.add_patch(Rectangle((cx - w / 2, cy - h / 2 + ry), w, h - 2 * ry, fc="white", ec="none", zorder=3))
        self.ax.plot([cx - w / 2, cx - w / 2], [cy - h / 2 + ry, cy + h / 2 - ry], color="black", lw=LW, zorder=4)
        self.ax.plot([cx + w / 2, cx + w / 2], [cy - h / 2 + ry, cy + h / 2 - ry], color="black", lw=LW, zorder=4)
        self.ax.add_patch(Ellipse((cx, cy + h / 2 - ry), w, 2 * ry, fc="white", ec="black", lw=LW, zorder=3))
        self.ax.add_patch(Ellipse((cx, cy - h / 2 + ry), w, 2 * ry, fc=GRAY, ec="black", lw=LW, zorder=4))
        self.txt(cx, cy + 0.1, text)
        return Node("cyl", cx, cy, w, h, text)

    def store(self, cx, cy, text, w=None, h=None, maxw=4.0):
        """DFD data store: open-ended rectangle (top and bottom lines + left bar)."""
        text = wrap(text, maxw)
        w = w or max(maxline(text) + 0.7, 2.0)
        h = h or max(nlines(text) * LINE_H + 0.3, 0.9)
        self.ax.add_patch(Rectangle((cx - w / 2, cy - h / 2), w, h, fc="white", ec="none", zorder=3))
        self.ax.plot([cx - w / 2, cx + w / 2], [cy - h / 2, cy - h / 2], color="black", lw=LW, zorder=4)
        self.ax.plot([cx - w / 2, cx + w / 2], [cy + h / 2, cy + h / 2], color="black", lw=LW, zorder=4)
        self.ax.plot([cx - w / 2 + 0.35, cx - w / 2 + 0.35], [cy - h / 2, cy + h / 2], color="black", lw=LW, zorder=4)
        self.txt(cx + 0.18, cy, text)
        return Node("store", cx, cy, w, h, text)

    def process(self, cx, cy, text, w=None, h=None, maxw=3.4):
        """DFD process: rounded rectangle with light fill."""
        return self.box(cx, cy, text, w=w, h=h, maxw=maxw, rounded=True)

    def boundary(self, x0, y0, x1, y1, label=None, dashed=True, label_x=None):
        self.ax.add_patch(
            Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec="black", lw=LW, ls=(0, (5, 3)) if dashed else "-", zorder=1)
        )
        if label:
            lx = label_x if label_x is not None else x0 + 0.15
            self.txt(lx, y0, label, ha="left", va="center", italic=True, bg=True, z=7)

    # ---- edges ------------------------------------------------------------
    def line(self, pts, dashed=False, arrow="end", lw=LW, z=2):
        ls = (0, (4, 2.5)) if dashed else "-"
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        if arrow == "none":
            self.ax.plot(xs, ys, color="black", lw=lw, ls=ls, zorder=z, solid_capstyle="butt")
            return
        # polyline up to the last point, arrowhead on last segment
        if len(pts) > 2:
            self.ax.plot(xs[:-1], ys[:-1], color="black", lw=lw, ls=ls, zorder=z, solid_capstyle="butt")
        self._head(pts[-2], pts[-1], dashed, lw, z, start=len(pts) <= 2)
        if arrow == "both":
            self._head(pts[1], pts[0], dashed, lw, z, start=len(pts) <= 2)

    def _head(self, p, q, dashed, lw, z, start):
        self.ax.annotate(
            "",
            xy=q,
            xytext=p,
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.38,head_width=0.16",
                color="black",
                lw=lw,
                ls=(0, (4, 2.5)) if (dashed and start) else "-",
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=z,
        )

    def edge(self, pts, label=None, lx=None, ly=None, dashed=False, arrow="end", lha="center"):
        self.line(pts, dashed=dashed, arrow=arrow)
        if label:
            if lx is None:
                (x0, y0), (x1, y1) = pts[0], pts[1]
                lx, ly = (x0 + x1) / 2, (y0 + y1) / 2
            self.txt(lx, ly, label, ha=lha, bg=True)

    # ---- sequence diagrams ---------------------------------------------------
    def lifeline(self, x, y0, y1):
        self.ax.plot([x, x], [y0, y1], color="black", lw=0.6, ls=(0, (6, 3)), zorder=1)

    def actor(self, x, y, label, above=False):
        r = 0.2
        self.ax.add_patch(Ellipse((x, y), 2 * r, 2 * r, fc="white", ec="black", lw=LW, zorder=3))
        self.ax.plot([x, x], [y + r, y + r + 0.5], color="black", lw=LW, zorder=3)
        self.ax.plot([x - 0.3, x + 0.3], [y + r + 0.18, y + r + 0.18], color="black", lw=LW, zorder=3)
        self.ax.plot([x, x - 0.28], [y + r + 0.5, y + r + 1.0], color="black", lw=LW, zorder=3)
        self.ax.plot([x, x + 0.28], [y + r + 0.5, y + r + 1.0], color="black", lw=LW, zorder=3)
        if above:
            self.txt(x, y - r - 0.15 - (nlines(label) - 1) * 0.23, label, va="center")
        else:
            self.txt(x, y + r + 1.0 + 0.28, label)

    def save(self, base):
        os.makedirs(os.path.dirname(base), exist_ok=True)
        self.fig.savefig(base + ".png", dpi=300, facecolor="white")
        self.fig.savefig(base + ".svg", facecolor="white")
        plt.close(self.fig)
        return (self.W, self.H)


class Seq:
    """Sequence diagram: lifelines with header boxes, messages, self-calls and fragments."""

    def __init__(self, c: Canvas, xs, names, top=0.2, head_h=None, maxw=None):
        self.c, self.xs = c, xs
        self.names = names
        gaps = [b - a for a, b in zip(xs, xs[1:])]
        maxw = maxw or (min(gaps) - 0.25 if gaps else 3.0)
        self.heads = []
        wrapped = [wrap(n, maxw) for n in names]
        hh = head_h or max(nlines(w) for w in wrapped) * LINE_H + 0.3
        self.head_h = hh
        self.top = top
        for x, w in zip(xs, wrapped):
            if w.startswith("@"):
                continue
        self.y = top + hh + 0.5
        self.wrapped = wrapped
        self.life_top = top + hh
        self.items = []

    def draw_heads(self, bottom):
        c = self.c
        for x, w, n in zip(self.xs, self.wrapped, self.names):
            if n.startswith("@actor:"):
                c.actor(x, self.top + 0.2, n[7:])
                c.lifeline(x, self.top + 1.8, bottom)
                continue
            bw = max(maxline(w) + 0.4, 1.4)
            c.ax.add_patch(Rectangle((x - bw / 2, self.top), bw, self.head_h, fc=GRAY, ec="black", lw=LW, zorder=3))
            c.txt(x, self.top + self.head_h / 2, w)
            c.lifeline(x, self.top + self.head_h, bottom)

    def msg(self, i, j, label, dashed=False, dy=None, maxw=None):
        c = self.c
        xa, xb = self.xs[i], self.xs[j]
        span = abs(xb - xa)
        label = wrap(label, maxw or max(span + 1.6, 2.6))
        n = nlines(label)
        y = self.y + n * 0.34 + 0.12
        mid = (xa + xb) / 2
        c.txt(mid, y - 0.26 - (n - 1) * 0.19, label, va="center", bg=True)
        # arrow end offsets
        d = 1 if xb > xa else -1
        c.line([(xa + 0.0, y), (xb, y)], dashed=dashed, arrow="end")
        self.y = y + (dy if dy is not None else 0.2)
        return y

    def selfmsg(self, i, label, maxw=3.6, side=1):
        c = self.c
        x = self.xs[i]
        label = wrap(label, maxw)
        n = nlines(label)
        w = 0.8
        y0 = self.y + 0.1
        y1 = y0 + 0.5
        c.line([(x, y0), (x + side * w, y0), (x + side * w, y1), (x, y1)], arrow="end")
        tx = x + side * (w + 0.12)
        c.txt(tx, (y0 + y1) / 2, label, ha="left" if side > 0 else "right", bg=True)
        self.y = max(y1, (y0 + y1) / 2 + n * LINE_H / 2) + 0.2
        return y1

    def frag_start(self):
        return self.y - 0.05

    def frag(self, kind, guard, y0, y1, x0, x1, dividers=()):
        """dividers: list of (y, guard)"""
        c = self.c
        c.ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec="black", lw=LW, zorder=1))
        tw = text_w(kind) + 0.35
        pts = [(x0, y0), (x0 + tw, y0), (x0 + tw, y0 + 0.28), (x0 + tw - 0.15, y0 + 0.42), (x0, y0 + 0.42)]
        c.ax.add_patch(Polygon(pts, fc="white", ec="black", lw=LW, zorder=4))
        c.txt(x0 + tw / 2 - 0.02, y0 + 0.2, kind, bold=True, z=7)
        c.txt(x0 + tw + 0.15, y0 + 0.2, "[" + guard + "]", ha="left", z=7)
        for y, g in dividers:
            c.ax.plot([x0, x1], [y, y], color="black", lw=LW, ls=(0, (5, 3)), zorder=2)
            c.txt(x0 + 0.15, y + 0.22, "[" + g + "]", ha="left", z=7)


def _dirvec(side):
    return {"t": (0, -1), "b": (0, 1), "l": (-1, 0), "r": (1, 0)}[side]


def crow(c: "Canvas", x, y, side, kind):
    """Crow's-foot end mark at border point (x, y); `side` = outward direction of the entity."""
    dx, dy = _dirvec(side)
    px, py = -dy, dx  # perpendicular

    def pt(d, lat=0.0):
        return (x + dx * d + px * lat, y + dy * d + py * lat)

    def seg(a, b):
        c.ax.plot([a[0], b[0]], [a[1], b[1]], color="black", lw=LW, zorder=5, solid_capstyle="butt")

    def circle(d):
        cx, cy = pt(d)
        c.ax.add_patch(Ellipse((cx, cy), 0.26, 0.26, fc="white", ec="black", lw=LW, zorder=6))

    if kind == "one":
        for d in (0.28, 0.46):
            seg(pt(d, -0.17), pt(d, 0.17))
    elif kind == "zero_one":
        seg(pt(0.28, -0.17), pt(0.28, 0.17))
        circle(0.58)
    elif kind == "zero_many":
        for lat in (-0.2, 0.0, 0.2):
            seg(pt(0.0, lat), pt(0.42, 0.0))
        circle(0.62)
    else:
        raise ValueError(kind)


def vhop(c: "Canvas", x, y_from, y_to, hop_y, arrow="end"):
    """Vertical line with a small semicircular hop at hop_y (crossing another line)."""
    import numpy as np

    d = 1 if y_to > y_from else -1
    r = 0.16
    a, b = hop_y - d * r, hop_y + d * r
    c.ax.plot([x, x], [y_from, a], color="black", lw=LW, zorder=2)
    t = np.linspace(0, np.pi, 20)
    xs = x + r * np.sin(t)
    ys = hop_y - d * r * np.cos(t)
    c.ax.plot(xs, ys, color="black", lw=LW, zorder=2)
    c._head((x, b), (x, y_to), False, LW, 2, start=True) if arrow != "none" else c.ax.plot([x, x], [b, y_to], color="black", lw=LW, zorder=2)
