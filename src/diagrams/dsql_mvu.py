#!/usr/bin/env python3
"""Diagrams for src/org/content/dsql-mvu.org.

    python3 src/diagrams/dsql_mvu.py           # what gets published
    python3 src/diagrams/dsql_mvu.py --review  # adds a D-number above each diagram

Writes src/org/content/diagrams/dsql-mvu/<name>.html, pulled in with #+INCLUDE.
Step names follow the post (allow, switch default, drain, decommission); no
API or CLI names, since the SDK/CLI aren't updated yet.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from svgkit import Diagram, write  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "org/content/diagrams/dsql-mvu"
W = 600
ALL = []

# Version colours reuse existing role classes so site.css needs no new rules
# (and no ?v= cache bump): steel for the current version, plum for the new one.
OLD, NEW = "read", "full"
V_OLD, V_NEW = "MVR.2025.1", "MVR.2026.1"


def diagram(fn):
    ALL.append(fn)
    return fn


def chip(d, x, y, w, h, label, role, state="on", size=11.5):
    """A version chip. state: default (solid), on (tinted), dim, gone (ghost)."""
    if state == "gone":
        d.rect(x, y, w, h, cls="ghost")
        d.text(x + w / 2, y + h / 2, label, cls="soft", size=size)
    elif state == "default":
        d.rect(x, y, w, h, cls=f"f solid {role}")
        d.text(x + w / 2, y + h / 2, label, cls="onfill b", size=size)
    else:
        d.card(x, y, w, h, label, role=role, size=size, cls="dim" if state == "dim" else "")


def qp(d, x, y, role, label, w=96, h=34, sub=None):
    d.rect(x, y, w, h, cls=f"f {role}")
    if sub:
        d.text(x + w / 2, y + 12, label, size=11.5, cls="b")
        d.text(x + w / 2, y + 25, sub, size=10.5, cls="soft")
    else:
        d.text(x + w / 2, y + h / 2, label, size=11.5, cls="b")


# -------------------------------------------------------- two versions ---

@diagram
def two_versions():
    d = Diagram("two-versions", W, 156, "Two versions at once: each connection picks a query processor version, over the same data")
    d.card(16, 20, 176, 36, "default connection", size=11.5)
    d.rect(16, 84, 176, 46, cls="box")
    d.text(104, 99, "PGOPTIONS=", cls="soft", size=11)
    d.text(104, 115, "amzn-cluster-version=…", size=10.5)
    qp(d, 246, 20, OLD, "QP", w=130, h=36, sub=V_OLD)
    qp(d, 246, 89, NEW, "QP", w=130, h=36, sub=V_NEW)
    d.arrow((192, 38), (242, 38), role=OLD)
    d.arrow((192, 107), (242, 107), role=NEW)
    d.text(311, 72, "the default for new connections", cls="note", size=11.5)
    d.text(311, 140, "opt in, per connection", cls="note", size=11.5)
    d.rect(434, 20, 150, 105, cls="box")
    d.text(509, 62, "journal +", size=12)
    d.text(509, 80, "storage", size=12)
    d.arrow((376, 38), (430, 50), role=OLD, both=True)
    d.arrow((376, 107), (430, 95), role=NEW, both=True)
    d.text(509, 140, "one copy: no data copied", cls="note tc ok", size=11.5)
    return d


# --------------------------------------------------------------- rollout ---

@diagram
def rollout():
    d = Diagram("rollout", W, 168, "Once allowed, you choose how traffic moves: for example canary, then 1%, then the default")
    stages = [("canary", 0.04), ("1% for a week", 0.01), ("switch default", 1.0)]
    for i, (name, share) in enumerate(stages):
        x = 16 + i * 196
        d.rect(x, 22, 176, 96, cls="plain")
        d.text(x + 88, 38, name, cls="b", size=12)
        d.rect(x + 14, 60, 148, 18, cls=f"f {OLD}", rx=2)
        d.rect(x + 14, 60, max(3, 148 * share), 18, cls=f"f solid {NEW}", rx=2)
        label = ("all new connections" if share == 1.0
                 else f"{'a few' if share > 0.02 else '1%'} on {V_NEW}")
        d.text(x + 88, 96, label, cls="note", size=11.5)
        if i < 2:
            d.arrow((x + 178, 70), (x + 194, 70), head=6)
    d.text(300, 146, "an example; the pace and the steps are up to you", cls="note", size=12)
    return d


@diagram
def default_switch():
    d = Diagram("default-switch", W, 232, "After switching the default, older connections age out within an hour")
    x0, x1, sw, hour = 40, 584, 250, 220
    conns = [(40, 180), (70, 200), (110, 150), (150, 216), (190, 205), (232, 218),
             (262, 200), (300, 180), (346, 210), (398, 170), (440, 160)]
    for i, (a, ln) in enumerate(conns):
        y = 40 + i * 13
        role = OLD if a < sw else NEW
        d.rect(a, y, min(ln, x1 - a), 8, cls=f"f {role}", rx=2)
    d.line(sw, 22, sw, 190, cls="s hot thick")
    d.text(sw, 12, "switch default", cls="tc hot b", size=12)
    d.bracket(sw, sw + hour, 196)
    d.text(sw + hour / 2, 210, f"≤ 1 hour: old connections hit max lifetime", cls="note", size=12)
    for i, (lbl, role) in enumerate(((V_OLD, OLD), (V_NEW, NEW))):
        d.rect(x0, 200 + i * 16, 10, 10, cls=f"f {role}", rx=2)
        d.text(x0 + 16, 205 + i * 16, lbl, cls="soft", anchor="start", size=10.5)
    return d


@diagram
def compat_guard():
    d = Diagram("compat-guard", W, 158, "While both versions are active, only what both can handle is allowed")
    cx = (360, 490)
    d.text(cx[0], 18, f"on {V_NEW}", cls="b", size=11.5)
    d.text(cx[1], 18, f"on {V_OLD}", cls="b", size=11.5)
    rows = [("SELECT uuidv7();", ("ok", "bad")),
            ("CREATE TABLE … DEFAULT uuidv7()", ("bad", "bad"))]
    for i, (sql, marks) in enumerate(rows):
        y = 34 + i * 46
        d.card(16, y, 280, 34, sql, size=11.5, anchor="start", pad=10)
        for x, m in zip(cx, marks):
            d.rect(x - 56, y, 112, 34, cls="plain")
            (d.check if m == "ok" else d.cross)(x, y + 17)
    d.text(300, 142, f"an {V_OLD} query processor couldn't fill in that default", cls="note", size=12)
    return d


def lifecycle(d, y0):
    stages = [("today", [(V_OLD, OLD, "default")]),
              ("allow", [(V_OLD, OLD, "default"), (V_NEW, NEW, "on")]),
              ("switch default", [(V_OLD, OLD, "on"), (V_NEW, NEW, "default")]),
              ("drain", [(V_OLD, OLD, "dim"), (V_NEW, NEW, "default")]),
              ("decommission", [(V_OLD, OLD, "gone"), (V_NEW, NEW, "default")])]
    pw, gap, x0 = 104, 12, 16
    xs = []
    for i, (name, vs) in enumerate(stages):
        x = x0 + i * (pw + gap)
        xs.append(x)
        d.rect(x, y0, pw, 92, cls="plain")
        d.text(x + pw / 2, y0 + 14, name, cls="b", size=11.5)
        for j, (lbl, role, state) in enumerate(vs):
            chip(d, x + 8, y0 + 30 + j * 30, pw - 16, 24, lbl, role, state, size=11)
        if i < len(stages) - 1:
            d.arrow((x + pw + 1, y0 + 46), (x + pw + gap - 1, y0 + 46), head=5)
    # docs: until decommission you can switch the default back, or cancel
    # (after a drain, revert the drain first)
    a, b = xs[1], xs[3] + pw
    d.bracket(a, b, y0 - 10, up=True, role="ok")
    d.text((a + b) / 2, y0 - 22, "reversible: switch back, or cancel", cls="note tc ok", size=12)
    d.text(xs[4] + pw / 2, y0 - 22, "point of no return", cls="note tc bad", size=12)
    d.line(xs[4] - gap / 2, y0 - 14, xs[4] - gap / 2, y0 + 100, cls="s bad thick")


@diagram
def lifecycle_steps():
    d = Diagram("lifecycle", W, 160, "The upgrade: allow, switch the default, drain, then decommission the old version")
    lifecycle(d, 48)
    d.rect(16, 150 - 4, 10, 10, cls=f"f solid {OLD}", rx=2)
    d.text(32, 151, "solid = the default", cls="soft", anchor="start", size=10.5)
    return d


# --------------------------------------------------------- qualification --

@diagram
def qualify():
    d = Diagram("qualify", W, 186, "Qualify on a test cluster: run the same tests against both versions and compare")
    ys = (56, 116)  # one row per version
    # one test suite, so nothing needs joining: a straight arrow to each version
    d.rect(16, 30, 150, 112, cls="box")
    d.text(91, 56, "your tests", cls="b", size=12)
    d.text(91, 84, "integration", size=11.5)
    d.text(91, 104, "performance", size=11.5)
    d.labelled_box(214, 14, 196, 146, "test cluster")
    for y, role, v in zip(ys, (OLD, NEW), (V_OLD, V_NEW)):
        qp(d, 242, y - 18, role, "QP", w=140, h=36, sub=v)
        d.arrow((166, y), (238, y), role=role)
    d.vbracket(424, ys[0], ys[1], left=False)
    d.text(440, 74, "compare:", cls="b", anchor="start", size=12)
    d.text(440, 92, "all pass?", cls="note", anchor="start", size=12)
    d.text(440, 108, "no regressions?", cls="note", anchor="start", size=12)
    d.text(312, 174, "production isn't involved", cls="note tc ok", size=12)
    return d


if __name__ == "__main__":
    ds = [fn() for fn in ALL]
    labels = [f"D{i:02d} · {d.name}" for i, d in enumerate(ds, 1)] if "--review" in sys.argv else None
    for nm in write(ds, OUT, labels=labels):
        print(nm)
