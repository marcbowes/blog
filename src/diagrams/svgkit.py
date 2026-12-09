"""Small SVG toolkit for blog diagrams.

Each diagram is written as an HTML fragment:

    <div class="diagram" id="dg-NAME"><svg class="dg" ...>...</svg></div>

and pulled into a post with

    #+INCLUDE: "diagrams/<post>/NAME.html" export html

The SVG is inlined (not an <img>), so colours come straight from the CSS
variables in content/assets/css/site.css and follow light/dark mode. Shapes
take a role class (full, incr, delta, hot, read, ok, bad, mute, ink) plus a
shape class (f filled, s stroked, h arrowhead, tc coloured text).

Arrowheads are drawn as plain polygons rather than <marker>s, so several
diagrams can share a page without id collisions and heads pick up colour
from the same role class as their line.
"""

from __future__ import annotations

import math
import random
from html import escape
from pathlib import Path

MONO_EM = 0.6  # JetBrains Mono / Menlo advance width


def mono_w(s: str, size: float = 13) -> float:
    return len(s) * size * MONO_EM


def n(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


class Diagram:
    def __init__(self, name: str, w: float, h: float, title: str):
        self.name, self.w, self.h, self.title = name, w, h, title
        self.parts: list[str] = []

    # ---- primitives -------------------------------------------------------

    def raw(self, s: str) -> None:
        self.parts.append(s)

    def rect(self, x, y, w, h, cls="box", rx=3):
        self.raw(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" '
                 f'rx="{n(rx)}" class="{cls}"/>')

    def circle(self, cx, cy, r, cls="f ink"):
        self.raw(f'<circle cx="{n(cx)}" cy="{n(cy)}" r="{n(r)}" class="{cls}"/>')

    def text(self, x, y, s, cls="", anchor="middle", size=None, rotate=None):
        attrs = f' font-size="{n(size)}"' if size else ""
        if rotate is not None:
            attrs += f' transform="rotate({n(rotate)} {n(x)} {n(y)})"'
        self.raw(f'<text x="{n(x)}" y="{n(y)}" text-anchor="{anchor}" '
                 f'class="{cls}"{attrs}>{escape(s)}</text>')

    def rich(self, x, y, parts, anchor="start", size=None, cls=""):
        """One line of text with per-span classes: parts = [(text, cls), ...]."""
        spans = "".join(f'<tspan class="{c}">{escape(t)}</tspan>' if c else escape(t)
                        for t, c in parts)
        attrs = f' font-size="{n(size)}"' if size else ""
        self.raw(f'<text x="{n(x)}" y="{n(y)}" text-anchor="{anchor}" class="{cls}"{attrs}>'
                 f'{spans}</text>')

    def line(self, x1, y1, x2, y2, cls="s ink"):
        self.raw(f'<line x1="{n(x1)}" y1="{n(y1)}" x2="{n(x2)}" y2="{n(y2)}" class="{cls}"/>')

    def polyline(self, pts, cls="s ink"):
        p = " ".join(f"{n(x)},{n(y)}" for x, y in pts)
        self.raw(f'<polyline points="{p}" class="{cls}"/>')

    def polygon(self, pts, cls="h ink"):
        p = " ".join(f"{n(x)},{n(y)}" for x, y in pts)
        self.raw(f'<polygon points="{p}" class="{cls}"/>')

    def path(self, d, cls="s ink"):
        self.raw(f'<path d="{d}" class="{cls}"/>')

    # ---- composites -------------------------------------------------------

    def arrow(self, *pts, role="ink", head=7.0, extra="", both=False):
        """Polyline through pts with a filled head at the end (and start if both)."""
        pts = list(pts)

        def trim(a, b):
            (x1, y1), (x2, y2) = a, b
            d = math.hypot(x2 - x1, y2 - y1) or 1
            return (x2 - (x2 - x1) / d * head * 0.8, y2 - (y2 - y1) / d * head * 0.8)

        body = pts[:]
        body[-1] = trim(pts[-2], pts[-1])
        if both:
            body[0] = trim(pts[1], pts[0])
        self.polyline(body, cls=f"s {role} {extra}".strip())
        self._head(pts[-2], pts[-1], role, head)
        if both:
            self._head(pts[1], pts[0], role, head)

    def _head(self, a, b, role, size):
        (x1, y1), (x2, y2) = a, b
        ang = math.atan2(y2 - y1, x2 - x1)
        w = size * 0.55
        p1 = (x2, y2)
        p2 = (x2 - size * math.cos(ang) + w * math.sin(ang),
              y2 - size * math.sin(ang) - w * math.cos(ang))
        p3 = (x2 - size * math.cos(ang) - w * math.sin(ang),
              y2 - size * math.sin(ang) + w * math.cos(ang))
        self.polygon([p1, p2, p3], cls=f"h {role}")

    def bracket(self, x1, x2, y, tick=6, role="ink", up=False, label=None,
                label_cls="note", size=12, gap=11):
        """Horizontal bracket |___| (ticks point up if up=False, i.e. sits below)."""
        t = -tick if not up else tick
        self.polyline([(x1, y + t), (x1, y), (x2, y), (x2, y + t)], cls=f"s thin {role}")
        if label:
            ly = y + (gap if not up else -gap)
            self.text((x1 + x2) / 2, ly, label, cls=label_cls, size=size)

    def vbracket(self, x, y1, y2, tick=6, role="ink", left=False):
        t = tick if left else -tick
        self.polyline([(x + t, y1), (x, y1), (x, y2), (x + t, y2)], cls=f"s thin {role}")

    def cross(self, x, y, r=6, role="bad"):
        self.line(x - r, y - r, x + r, y + r, cls=f"s thick {role}")
        self.line(x - r, y + r, x + r, y - r, cls=f"s thick {role}")

    def check(self, x, y, r=6, role="ok"):
        self.polyline([(x - r, y), (x - r * 0.3, y + r * 0.7), (x + r, y - r * 0.8)],
                      cls=f"s thick {role}")

    def strike(self, x1, x2, y, role="bad"):
        self.line(x1, y, x2, y, cls=f"s {role}")

    def card(self, x, y, w, h, label, role=None, cls="", size=12.5, anchor="middle",
             pad=8, text_cls=""):
        """A filled box with one line of mono text."""
        shape = f"f {role}" if role else "box"
        self.rect(x, y, w, h, cls=f"{shape} {cls}".strip())
        tx = {"middle": x + w / 2, "start": x + pad, "end": x + w - pad}[anchor]
        self.text(tx, y + h / 2, label, cls=f"{text_cls} {cls}".strip(), anchor=anchor, size=size)

    def labelled_box(self, x, y, w, h, title, cls="plain", size=11.5):
        """A container with a small title in its top-left corner."""
        self.rect(x, y, w, h, cls=cls)
        self.text(x + 8, y + 11, title, cls="soft", anchor="start", size=size)

    def store(self, x, y, w, h, label, role="read", size=12.5, sub=None):
        """A storage-server cylinder."""
        ry = min(7, h * 0.14)
        d = (f"M{n(x)},{n(y + ry)} a{n(w / 2)},{n(ry)} 0 0 1 {n(w)},0 "
             f"v{n(h - 2 * ry)} a{n(w / 2)},{n(ry)} 0 0 1 {n(-w)},0 z")
        self.path(d, cls=f"f {role}")
        self.path(f"M{n(x)},{n(y + ry)} a{n(w / 2)},{n(ry)} 0 0 0 {n(w)},0",
                  cls=f"s thin {role}")
        cy = y + h / 2 + ry / 2
        if sub:
            self.text(x + w / 2, cy - 7, label, size=size)
            self.text(x + w / 2, cy + 8, sub, cls="soft", size=size - 2)
        else:
            self.text(x + w / 2, cy, label, size=size)

    def badge(self, x, y, s, role="hot", r=9, size=11):
        """Numbered circle, for step order."""
        self.circle(x, y, r, cls=f"f solid {role}")
        # text on a solid fill uses the page background colour for contrast
        self.text(x, y + 0.5, s, cls="b onfill", size=size)

    # ---- output -----------------------------------------------------------

    def render(self, review: str | None = None) -> str:
        head = f'<div class="dg-review">{escape(review)}</div>\n' if review else ""
        t = escape(self.title)
        return (
            f'<div class="diagram" id="dg-{self.name}">\n{head}'
            f'<svg class="dg" xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {n(self.w)} {n(self.h)}" width="{n(self.w)}" height="{n(self.h)}" '
            f'role="img" aria-label="{t}">\n<title>{t}</title>\n'
            + "\n".join(self.parts)
            + "\n</svg>\n</div>\n"
        )


# ---- shared pictures -------------------------------------------------------

def split(rng: random.Random, y0: float, y1: float, k: int, jitter=0.45):
    """Cut [y0, y1] into k uneven chunks; returns list of (a, b)."""
    step = (y1 - y0) / k
    cuts = [y0] + [y0 + step * (i + rng.uniform(-jitter, jitter)) for i in range(1, k)] + [y1]
    cuts.sort()
    return list(zip(cuts[:-1], cuts[1:]))


def layers(d: Diagram, x0, y0, h, *, seed=7, n_incr=4, n_delta=10, full_w=46,
           incr_w=36, delta_w=7, style=None, labels=True, axis=True, chunked=True):
    """The keys x time picture: one full, some incrementals, many thin deltas.

    Keys run top (low) to bottom (high); time runs left to right. Every
    column is cut into chunks by key, at boundaries that don't line up.
    `style(kind, col, a, b)` may return extra classes per chunk, e.g. "dim".
    Returns geometry so callers can draw overlays.
    """
    rng = random.Random(seed)
    if chunked:
        split_ = split
    else:
        split_ = lambda _r, a, b, *_: [(a, b)]  # noqa: E731
    cols = []
    x = x0
    cols.append(dict(kind="full", x=x, w=full_w, chunks=split_(rng, y0, y0 + h, 4, 0.25)))
    x += full_w + 9
    for _ in range(n_incr):
        cols.append(dict(kind="incr", x=x, w=incr_w,
                         chunks=split_(rng, y0, y0 + h, rng.choice([3, 4, 5]))))
        x += incr_w + 4
    x += 5
    for _ in range(n_delta):
        cols.append(dict(kind="delta", x=x, w=delta_w,
                         chunks=split_(rng, y0, y0 + h, rng.choice([4, 5, 6, 7]), 0.4)))
        x += delta_w + 3
    x_end = x - 3

    gap = 1.6
    for ci, c in enumerate(cols):
        for a, b in c["chunks"]:
            extra = style(c["kind"], ci, a, b) if style else ""
            d.rect(c["x"], a + gap / 2, c["w"], b - a - gap, cls=f"f {c['kind']} {extra}".strip(), rx=1.5)

    geo = dict(cols=cols, x0=x0, x1=x_end, y0=y0, y1=y0 + h)
    fulls = [c for c in cols if c["kind"] == "full"]
    incrs = [c for c in cols if c["kind"] == "incr"]
    deltas = [c for c in cols if c["kind"] == "delta"]
    geo["groups"] = dict(
        full=(fulls[0]["x"], fulls[-1]["x"] + fulls[-1]["w"]),
        incr=(incrs[0]["x"], incrs[-1]["x"] + incrs[-1]["w"]),
        delta=(deltas[0]["x"], deltas[-1]["x"] + deltas[-1]["w"]),
    )
    if labels:
        ly = y0 + h + 14
        for kind, name in (("full", "full"), ("incr", "incrementals"), ("delta", "deltas")):
            a, b = geo["groups"][kind]
            d.text((a + b) / 2, ly, name, cls="soft", size=11.5)
    if axis:
        ay = y0 + h + 32
        d.arrow((x0, ay), (x_end, ay), role="mute", head=6)
        d.text(x_end + 6, ay, "time", cls="soft", anchor="start", size=11)
        kx = x0 - 14
        d.arrow((kx, y0), (kx, y0 + h), role="mute", head=6)
        d.text(kx - 7, y0 + h / 2, "keys", cls="soft", size=11, rotate=-90)
    return geo


def timeline(d: Diagram, x0, x1, ys, yd, slots, *, fulls=(0,), every=3, incr_until=None,
             style=None, hs=20, hd=20, row_labels=True, axis=True):
    """Time-only view: a snapshot row (incremental spans + full markers) over
    a delta row (one sliver per slot). `style(kind, a, b)` returns extra
    classes, or "ghost" to draw the item as deleted. Returns sx(slot) -> x.
    """
    sw = (x1 - x0) / slots
    sx = lambda s: x0 + s * sw  # noqa: E731
    incr_until = slots if incr_until is None else incr_until

    def cls_for(kind, a, b):
        extra = style(kind, a, b) if style else ""
        return "ghost" if extra == "ghost" else f"f {kind} {extra}".strip()

    for s in range(slots):
        d.rect(sx(s) + 1, yd, sw - 2, hd, cls=cls_for("delta", s, s + 1), rx=1.5)
    k = 0
    while (k + 1) * every <= incr_until:
        a, b = k * every, (k + 1) * every
        d.rect(sx(a) + 1.5, ys, (b - a) * sw - 3, hs, cls=cls_for("incr", a, b), rx=1.5)
        k += 1
    for f in fulls:
        c = cls_for("full", f, f)
        if c != "ghost":
            c = c.replace("f full", "f solid full")
        d.rect(sx(f) - 3.5, ys - 5, 7, hs + 10, cls=c, rx=1.5)
    if row_labels:
        d.text(x0 - 10, ys + hs / 2, "snapshots", cls="soft", anchor="end", size=11)
        d.text(x0 - 10, yd + hd / 2, "deltas", cls="soft", anchor="end", size=11)
    if axis:
        ay = yd + hd + 16
        d.arrow((x0, ay), (x1, ay), role="mute", head=6)
        d.text(x1, ay + 13, "time", cls="soft", anchor="end", size=11)
    return sx


def write(diagrams, out_dir: Path, labels=None):
    """Write one fragment per diagram; drop fragments for diagrams that no longer exist."""
    out_dir.mkdir(parents=True, exist_ok=True)
    names = []
    for i, d in enumerate(diagrams):
        (out_dir / f"{d.name}.html").write_text(d.render(labels[i] if labels else None))
        names.append(d.name)
    for stale in out_dir.glob("*.html"):
        if stale.stem not in names:
            stale.unlink()
    return names
