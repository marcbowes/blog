#!/usr/bin/env python3
"""Diagrams for src/org/content/dsql-snapshots.org.

    python3 src/diagrams/dsql_snapshots.py           # what gets published
    python3 src/diagrams/dsql_snapshots.py --review  # adds a D-number above each diagram

Writes src/org/content/diagrams/dsql-snapshots/<name>.html, which the post
pulls in with #+INCLUDE. Examples follow the post: table baz is oid 36648,
LSNs are small dense integers.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from svgkit import Diagram, layers, timeline, write  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "org/content/diagrams/dsql-snapshots"
W = 600
ALL = []


def diagram(fn):
    ALL.append(fn)
    return fn


def tiles(d, x0, y, labels, tw, g=6, h=30, roles=None, size=12):
    xs = []
    for i, s in enumerate(labels):
        x = x0 + i * (tw + g)
        role = (roles or {}).get(i)
        if role == "ghost":
            d.rect(x, y, tw, h, cls="ghost")
            d.text(x + tw / 2, y + h / 2, s, cls="soft", size=size)
        else:
            d.card(x, y, tw, h, s, role=role, size=size)
        xs.append(x)
    return xs


# ----------------------------------------------------------------- keys ----

@diagram
def keyspace():
    d = Diagram("keyspace", W, 140, "Every row is one key in a single sorted keyspace")
    y, h = 44, 32
    d.rect(16, y, 110, h, cls="box")
    d.rect(132, y, 24, h, cls="ghost")
    d.rect(162, y, 156, h, cls="box")
    d.rect(324, y, 24, h, cls="ghost")
    d.rect(354, y, 156, h, cls="box")
    d.rect(516, y, 68, h, cls="ghost")
    d.text(71, y + h / 2, "catalog", cls="soft", size=12)
    d.text(144, y + h / 2, "…", cls="soft")
    d.text(336, y + h / 2, "…", cls="soft")
    d.text(550, y + h / 2, "… →", cls="soft")
    d.text(240, 28, "foo · oid 36634", size=12)
    d.text(432, 28, "bar · oid 36641", size=12)
    for x, k in ((240, "36634/a"), (396, "36641/b"), (468, "36641/c")):
        d.circle(x, y + h / 2, 5, cls="f solid hot")
        d.text(x, y + h + 16, k, size=12)
    d.text(300, 124, "sorted by oid, then by primary key", cls="note", size=12.5)
    return d


@diagram
def tx_lsn():
    d = Diagram("tx-lsn", W, 180, "Transactions in the journal; every change carries its transaction's LSN")
    txs = [("LSN 1", ["insert 36648/1 → (1, 0)"]),
           ("LSN 2", ["update 36648/1 → (1, 1)"]),
           ("LSN 3", ["insert 36648/2 → (2, 0)", "insert 36648/3 → (3, 0)"])]
    for i, (lsn, changes) in enumerate(txs):
        x = 16 + i * 192
        h = 30 + 36 * len(changes) + (16 if len(changes) > 1 else 6)
        d.rect(x, 12, 184, h, cls="plain")
        d.text(x + 10, 26, lsn, cls="b", anchor="start", size=12)
        for j, c in enumerate(changes):
            d.card(x + 7, 40 + j * 36, 170, 28, c, size=11)
        if len(changes) > 1:
            d.text(x + 92, 40 + 36 * len(changes) + 4, "two changes, one LSN", cls="note tc hot", size=12)
    d.arrow((16, 164), (510, 164), role="mute", head=6)
    d.text(518, 164, "LSN order", cls="soft", anchor="start", size=11)
    return d


# --------------------------------------------------------------- deltas ----

@diagram
def delta_flush():
    d = Diagram("delta-flush", W, 214, "Every three transactions, the journal's changes are flushed to S3 as deltas")
    x0, tw = 110, 62
    xs = tiles(d, x0, 36, [f"LSN {i}" for i in range(1, 8)], tw, roles={6: "hot"}, size=11.5)
    end = xs[6] + tw
    d.text(16, 51, "journal", cls="b", anchor="start")
    d.text(end, 20, "LSN 7: not in S3 yet, but durable in the journal", cls="note tc hot",
           anchor="end", size=12)
    d.labelled_box(96, 120, 488, 80, "S3")
    for a, b, name in ((0, 2, "deltas/1-3.csv · 4 rows"), (3, 5, "deltas/4-6.csv · 3 rows")):
        x1, x2 = xs[a], xs[b] + tw
        cx = (x1 + x2) / 2
        d.bracket(x1, x2, 78, role="delta")
        d.arrow((cx, 80), (cx, 148), role="delta")
        d.card(cx - 92, 150, 184, 32, name, role="delta", size=11.5)
    return d


@diagram
def compaction():
    d = Diagram("compaction", W, 222, "Snapper compacts four deltas into an incremental with one version per key")
    d.labelled_box(16, 14, 214, 196, "deltas/1-3.csv")
    rows = ["36648/1 → (1, 0)  @1", "36648/1 → (1, 1)  @2",
            "36648/2 → (2, 0)  @3", "36648/3 → (3, 0)  @3"]
    for i, r in enumerate(rows):
        y = 36 + i * 36
        d.card(26, y, 194, 28, r, role="delta", size=12, cls="dim" if i == 0 else "")
        if i == 0:
            d.strike(48, 198, y + 14)
    d.text(123, 192, "4 rows", cls="note", size=12)

    d.card(252, 94, 96, 34, "Snapper", cls="", size=12.5, text_cls="b")
    d.arrow((230, 111), (250, 111))
    d.arrow((348, 111), (368, 111))

    d.labelled_box(370, 14, 214, 196, "incrementals/1-3.csv")
    rows = ["36648/1 → (1, 1)  @2", "36648/2 → (2, 0)  @3", "36648/3 → (3, 0)  @3"]
    for i, r in enumerate(rows):
        d.card(380, 36 + i * 36, 194, 28, r, role="incr", size=12)
    d.text(477, 192, "3 rows: latest version per key", cls="note", size=12)
    return d


@diagram
def load_path():
    d = Diagram("load-path", W, 214, "A new server loads the incremental, then deltas, then the journal")
    d.labelled_box(16, 14, 270, 108, "S3")
    d.card(28, 36, 246, 30, "incrementals/1-3 · 3 rows", role="incr", size=12)
    d.card(28, 78, 246, 30, "deltas/4-6 · 3 rows", role="delta", size=12)
    d.labelled_box(16, 136, 270, 62, "journal")
    d.card(28, 158, 246, 30, "LSN 7 · 1 row", size=12)
    d.store(470, 64, 110, 88, "new server", role="read")
    for i, (y, ty) in enumerate(((51, 92), (93, 108), (173, 124))):
        d.arrow((278, y), (466, ty), role="read")
        bx = 278 + (466 - 278) * 0.38
        d.badge(bx, y + (ty - y) * 0.38, str(i + 1), role="read")
    d.text(525, 176, "7 rows, not 8", cls="note", size=12.5)
    return d


@diagram
def mvcc():
    d = Diagram("mvcc", W, 238, "A read as of LSN 1 needs a version the incremental dropped")
    X = lambda i: 136 + (i - 1) * 72  # noqa: E731
    d.line(100, 176, 590, 176, cls="s mute")
    for i in range(1, 8):
        d.line(X(i), 172, X(i), 180, cls="s mute")
        d.text(X(i), 191, str(i), cls="soft", size=11.5)
    d.text(16, 191, "LSN", cls="soft", anchor="start", size=11.5)

    d.text(16, 136, "36648/1", cls="b", anchor="start", size=12)
    d.text(16, 152, "deltas", cls="note", anchor="start", size=11.5)
    for i, v in ((1, "(1, 0)"), (2, "(1, 1)"), (4, "(1, 2)"), (7, "(1, 3)")):
        d.card(X(i) - 31, 124, 62, 24, v, role="delta", size=11.5)

    d.text(16, 95, "snapshot", cls="note", anchor="start", size=11.5)
    d.rect(X(1) - 34, 82, X(3) - X(1) + 68, 26, cls="f incr")
    d.text(X(3) + 26, 95, "incremental 1-3: (1, 1)", anchor="end", size=11.5)

    d.text(X(1) - 34, 18, "read as of LSN 1 needs (1, 0)", cls="note tc read", anchor="start", size=12.5)
    d.arrow((X(1), 28), (X(1), 121), role="read", extra="dash")
    d.cross(X(1), 95, 5)
    d.bracket(X(1) - 31, X(7) + 31, 210)
    d.text(363, 224, "keeping the last 10 transactions means keeping every one of these deltas",
           cls="note", size=12)
    return d


# ------------------------------------------------------------ full snaps ----

@diagram
def full_from_incr():
    d = Diagram("full-from-incr", W, 262, "Two incrementals merge into a full snapshot as of LSN 6")
    for k, (title, rows, y0) in enumerate((
            ("incrementals/1-3", ["36648/1 → (1, 1)  @2", "36648/2 → (2, 0)  @3", "36648/3 → (3, 0)  @3"], 14),
            ("incrementals/4-6", ["36648/1 → (1, 2)  @4", "36648/2 → (2, 1)  @5", "36648/3 → (3, 1)  @6"], 138))):
        d.labelled_box(16, y0, 216, 112, title)
        for i, r in enumerate(rows):
            d.card(26, y0 + 22 + i * 29, 196, 24, r, role="incr", size=11.5, cls="dim" if k == 0 else "")
    d.card(258, 115, 96, 34, "Snapper", size=12.5, text_cls="b")
    d.arrow((232, 70), (256, 124))
    d.arrow((232, 194), (256, 140))
    d.arrow((354, 132), (378, 132))
    d.labelled_box(380, 76, 204, 112, "full @ LSN 6")
    for i, r in enumerate(["36648/1 → (1, 2)  @4", "36648/2 → (2, 1)  @5", "36648/3 → (3, 1)  @6"]):
        d.card(390, 98 + i * 29, 184, 24, r, role="full", size=11.5)
    d.text(482, 208, "same merge, incrementals in", cls="note", size=12)
    return d


@diagram
def layers_hero():
    d = Diagram("layers", W, 250, "Snapshots by key and time: a full, incrementals on top, then deltas")
    geo = layers(d, 141, 44, 160, chunked=False)
    g = geo["groups"]
    centres = [(a + b) / 2 for a, b in (g["full"], g["incr"], g["delta"])]
    for i, cx in enumerate(centres):
        d.badge(cx, 22, str(i + 1))
    for a, b in zip(centres, centres[1:]):
        d.arrow((a + 13, 22), (b - 13, 22), role="hot", head=6)
    d.text(geo["x1"] + 16, 70, "load the latest full,", cls="note", anchor="start", size=12)
    d.text(geo["x1"] + 16, 86, "the incrementals", cls="note", anchor="start", size=12)
    d.text(geo["x1"] + 16, 102, "after it, then top", cls="note", anchor="start", size=12)
    d.text(geo["x1"] + 16, 118, "up with deltas", cls="note", anchor="start", size=12)
    return d


# -------------------------------------------------------------- chunking ----

@diagram
def chunked_window():
    d = Diagram("chunked-window", W, 214, "One window of deltas, cut into four files by id")
    names = ["0-250000", "250000-500000", "500000-750000", "750000-1000000"]
    top, ch = 16, 44
    for i, nm in enumerate(names):
        y = top + i * (ch + 4)
        dim = "dim" if i else ""
        d.rect(190, y, 70, ch, cls=f"f delta {dim}".strip())
        d.text(274, y + 14, f"deltas/1-15/{nm}.csv", anchor="start", size=12, cls=dim)
        d.text(274, y + 31, "250,000 rows" + ("" if i == 0 else " · skipped"),
               cls=f"note {dim}".strip(), anchor="start", size=11.5)
    d.text(70, top + 10, "id 3", cls="b tc hot", size=12.5)
    d.arrow((96, top + 10), (186, top + 10), role="hot")
    d.text(70, top + 28, "only needs", cls="note", size=12)
    d.text(70, top + 43, "the first file", cls="note", size=12)
    return d


@diagram
def any_range():
    d = Diagram("any-range", W, 250, "Building a server for any key range: only the overlapping chunks are read")
    y0, h = 34, 170
    b0, b1 = y0 + 0.16 * h, y0 + 0.47 * h

    def style(kind, ci, a, b):
        return "" if (b > b0 and a < b1) else "dim"

    geo = layers(d, 70, y0, h, style=style)
    d.rect(geo["x0"] - 5, b0, geo["x1"] - geo["x0"] + 10, b1 - b0, cls="s hot thick", rx=2)
    mid = (b0 + b1) / 2
    d.arrow((geo["x1"] + 8, mid), (472, mid), role="hot")
    ax = (geo["x1"] + 8 + 472) / 2
    d.text(ax, mid - 28, "requested", cls="tc hot b", size=12)
    d.text(ax, mid - 13, "range", cls="tc hot b", size=12)
    d.store(478, mid - 38, 104, 76, "new server", role="read", sub="this range only")
    return d


@diagram
def chunk_skip():
    d = Diagram("chunk-skip", W, 204, "Reading one sorted chunk: stop early, or skip to the one key you need")
    x0, x1 = 150, 570
    d.text(16, 38, "keys 0-10", cls="b", anchor="start", size=12.5)
    d.text(16, 55, "stop early", cls="note", anchor="start", size=12)
    d.rect(x0, 30, 34, 26, cls="f read")
    d.rect(x0 + 36, 30, x1 - x0 - 36, 26, cls="ghost")
    d.text((x0 + 36 + x1) / 2, 43, "never downloaded", cls="note", size=12)
    d.line(x0 + 35, 22, x0 + 35, 64, cls="s hot thick")
    d.text(x0, 70, "0", cls="soft", size=11)
    d.text(x0 + 35, 70, "10", cls="soft", size=11)
    d.text(x1, 70, "1000", cls="soft", anchor="end", size=11)

    d.text(16, 128, "key 999", cls="b", anchor="start", size=12.5)
    d.text(16, 145, "worst case", cls="note", anchor="start", size=12)
    d.rect(x0, 120, x1 - x0 - 10, 26, cls="f mute")
    d.text((x0 + x1 - 10) / 2, 133, "downloaded, then skipped", cls="note", size=12)
    d.rect(x1 - 8, 120, 8, 26, cls="f solid read", rx=1.5)
    d.arrow((x1 - 4, 98), (x1 - 4, 116), role="read", head=6)
    d.text(x0, 160, "0", cls="soft", size=11)
    d.text(x1 - 4, 160, "999", cls="soft", anchor="end", size=11)
    d.text(300, 190, "small chunks keep the worst case cheap", cls="note", size=12.5)
    return d


@diagram
def small_partitions():
    d = Diagram("small-partitions", W, 196, "One 100 GiB partition loads slowly; a hundred 1 GiB partitions load in parallel")
    d.text(16, 26, "one 100 GiB", cls="b", anchor="start", size=12.5)
    d.text(16, 43, "partition", cls="b", anchor="start", size=12.5)
    d.rect(180, 20, 404, 22, cls="plain")
    d.rect(180, 20, 120, 22, cls="f read")
    d.text(576, 31, "15 minutes or more", cls="note", anchor="end", size=12)

    d.text(16, 96, "100 × 1 GiB", cls="b", anchor="start", size=12.5)
    d.text(16, 113, "partitions", cls="b", anchor="start", size=12.5)
    for r in range(3):
        for c in range(12):
            x, y = 180 + c * 34, 80 + r * 20
            if r == 2 and c == 11:
                d.text(x + 14, y + 7, "…", cls="soft")
                continue
            d.rect(x, y, 28, 14, cls="f read", rx=2)
    d.text(382, 160, "less data each, all at once, straight from S3", cls="note", size=12.5)
    d.text(382, 180, "the old partition keeps serving the whole time", cls="note", size=12.5)
    return d


# ---------------------------------------------------------------- backup ----

@diagram
def backup():
    d = Diagram("backup", W, 250, "A backup copies the latest full, its incrementals, and deltas up to the backup LSN")
    cut = 12  # column index the backup LSN falls before

    def style(kind, ci, a, b):
        return "dim" if ci >= cut else ""

    geo = layers(d, 60, 44, 160, style=style)
    lx = geo["cols"][cut]["x"] - 1.5
    d.line(lx, 30, lx, 208, cls="s hot thick")
    d.text(lx, 18, "backup LSN", cls="tc hot b", size=12)
    mid = 124
    d.arrow((geo["x1"] + 8, mid), (446, mid), role="hot")
    d.text((geo["x1"] + 446) / 2 + 4, mid - 12, "copy", cls="note", size=12)
    d.card(450, mid - 30, 134, 60, "", size=12)
    d.text(517, mid - 9, "AWS Backup", cls="b", size=12.5)
    d.text(517, mid + 10, "vault", cls="soft", size=11.5)
    return d


# ------------------------------------------------------------------ pitr ----

@diagram
def retention():
    d = Diagram("retention", W, 168, "Covered deltas and older snapshots are deleted, except the last five minutes of deltas")
    S, keep_from = 30, 25

    def style(kind, a, b):
        if kind == "full":
            return "ghost" if a < 24 else ""
        if kind == "incr":
            return "ghost" if b <= 24 else ""
        return "" if (a >= keep_from or a >= 27) else "ghost"

    sx = timeline(d, 96, 584, 36, 70, S, fulls=(0, 24), incr_until=27, style=style, axis=False)
    d.text(sx(0), 16, "deleted once something newer covers them", cls="note", anchor="start", size=12)
    d.text(sx(S), 16, "now", cls="soft", anchor="end", size=11)
    d.bracket(sx(keep_from), sx(S), 102, role="hot")
    d.text(sx(S), 118, "last 5 minutes of deltas: kept for running transactions", cls="note tc hot",
           anchor="end", size=12)
    d.arrow((sx(0), 140), (sx(S), 140), role="mute", head=6)
    d.text(sx(S), 153, "time", cls="soft", anchor="end", size=11)
    return d


@diagram
def pitr():
    d = Diagram("pitr", W, 176, "PITR: the retention window starts at a full; restore to any point inside it")
    S, win, p = 36, 6, 26          # window opens at the full at slot 6
    f_old, f_new = 6, 18
    ys, yd = 70, 104

    def style(kind, a, b):
        if a < win:
            return "ghost"         # before the window: deleted, snapshots too
        if kind == "full":
            return "" if a == f_new else "dim"
        if kind == "incr":
            return "solid" if (a >= f_new and b <= 24) else "dim"
        return "solid" if 24 <= a < p else "dim"

    sx = timeline(d, 96, 584, ys, yd, S, fulls=(f_old, f_new), incr_until=33, style=style,
                  axis=False)
    # retention window, opening exactly at the older full
    d.bracket(sx(win) - 3.5, sx(S), 36, up=True, role="ink")
    d.text((sx(win) + sx(S)) / 2, 22, "retention window: every snapshot and delta kept",
           cls="note", size=12)
    d.text(sx(0), 146, "before the", cls="note", anchor="start", size=11.5)
    d.text(sx(0), 161, "window: deleted", cls="note", anchor="start", size=11.5)
    # restore point, and the three things a restore to it loads
    px = sx(p)
    d.line(px, 46, px, 140, cls="s hot thick")
    d.text(px, 162, "restore point", cls="tc hot b", size=12)
    d.badge(sx(f_new), 52, "1", r=8, size=10)
    d.badge(sx(21), 52, "2", r=8, size=10)
    d.badge(sx(25), 140, "3", r=8, size=10)
    return d


@diagram
def fork():
    d = Diagram("fork", W, 222, "A PITR fork: the new cluster starts from the old one's history, copying nothing")
    S, p = 30, 18
    sx = timeline(d, 120, 584, 30, 58, S, fulls=(0, 12, 24), incr_until=30, axis=False,
                  row_labels=False, hs=18, hd=18)
    d.text(16, 48, "source", cls="b", anchor="start", size=12.5)
    d.text(16, 65, "keeps running", cls="note", anchor="start", size=12)

    # the new cluster: its own snapshots and deltas from p onward
    y2s, y2d = 140, 168
    px = sx(p)
    for s in range(p, S):
        d.rect(sx(s) + 1, y2d, sx(1) - sx(0) - 2, 18, cls="f delta", rx=1.5)
    for a in range(p, S - 2, 3):
        d.rect(sx(a) + 1.5, y2s, (sx(3) - sx(0)) - 3, 18, cls="f incr", rx=1.5)
    d.text(16, 158, "new cluster", cls="b", anchor="start", size=12.5)
    d.text(16, 175, "its own deltas", cls="note", anchor="start", size=12)

    d.line(px, 20, px, 196, cls="s hot thick")
    d.text(px, 208, "fork point", cls="tc hot b", size=12)
    d.arrow((px - 8, 112), (sx(0) + 4, 112), role="hot", extra="dash")
    d.text((sx(0) + px) / 2, 126, "reads the source's history: nothing copied",
           cls="note tc hot", size=12)
    return d


# ------------------------------------------------------------------- ddl ----

@diagram
def index_kv():
    d = Diagram("index-kv", W, 184, "An INSERT writes two key-values: the row, and its index entry")
    d.card(60, 12, 480, 32, "INSERT INTO my_table (id, my_column) VALUES (1, 100);", size=11.5)
    y = 104
    d.rect(16, y, 272, 46, cls="box")
    d.rect(294, y, 22, 46, cls="ghost")
    d.rect(322, y, 262, 46, cls="box")
    d.text(152, 92, "my_table · $table_oid", cls="soft", size=11.5)
    d.text(453, 92, "my_index_name · $index_oid", cls="soft", size=11.5)
    d.card(32, y + 9, 240, 28, "$table_oid/1 → (1, 100)", role="hot", size=11.5)
    d.card(336, y + 9, 234, 28, "$index_oid/100 → (1)", role="hot", size=11.5)
    d.arrow((220, 44), (152, 80), role="hot")
    d.arrow((380, 44), (453, 80), role="hot")
    d.text(300, 172, "the index gets its own oid, so its entries sort into their own range",
           cls="note", size=12)
    return d


@diagram
def ddl():
    d = Diagram("ddl", W, 272, "An async index build: live maintenance after the start LSN, backfill from snapshots before it")
    bx = 332
    d.line(16, 250, 584, 250, cls="s mute")
    d.text(584, 262, "LSN", cls="soft", anchor="end", size=11)
    d.line(bx, 26, bx, 254, cls="s hot thick")
    d.text(bx, 14, "build starts", cls="tc hot b", size=12)

    # after: maintained live
    d.text(462, 44, "maintained live", cls="b", size=12.5)
    for i in range(3):
        x = 350 + i * 78
        d.rect(x, 62, 70, 64, cls="plain")
        d.card(x + 6, 68, 58, 24, "row", size=11)
        d.card(x + 6, 96, 58, 24, "index", role="hot", size=11)
    d.text(462, 144, "each new write also", cls="note", size=12)
    d.text(462, 160, "writes its index entry", cls="note", size=12)

    # before: backfill from a snapshot as of the build start
    d.text(140, 44, "the table, as of the start", cls="soft", size=11.5)
    layers(d, 40, 58, 96, n_incr=3, n_delta=6, full_w=34, incr_w=28, delta_w=6,
           labels=False, axis=False, seed=11)
    d.arrow((140, 160), (140, 184))
    d.card(84, 188, 112, 32, "backfill", size=12.5, text_cls="b")
    d.text(140, 234, "a separate fleet, reading S3", cls="note", size=12)
    # the index's new full snapshot, slotted in at the build start
    for k, (a, b) in enumerate(((58, 84), (86, 120), (122, 154))):
        d.rect(272, a, 46, b - a, cls="f full", rx=1.5)
    d.text(295, 44, "index", cls="tc full b", size=11.5)
    d.arrow((196, 204), (295, 160), role="full")
    return d


@diagram
def unique():
    d = Diagram("unique", W, 236, "Validating a unique index: duplicates are neighbours in sorted order")
    d.text(270, 14, "backfill output, sorted by index key", cls="note", size=12)
    rows = ["98 → pk 4", "99 → pk 12", "100 → pk 1", "100 → pk 9", "101 → pk 3", "105 → pk 7"]
    for i, r in enumerate(rows):
        y = 30 + i * 32
        role = "bad" if i in (2, 3) else "full"
        d.card(170, y, 200, 26, r, role=role, size=12)
    d.text(156, 30 + 2 * 32 + 13, "prev", cls="soft", anchor="end", size=11.5)
    d.text(156, 30 + 3 * 32 + 13, "next", cls="soft", anchor="end", size=11.5)
    d.vbracket(380, 30 + 2 * 32, 30 + 3 * 32 + 26, role="bad")
    d.text(392, 30 + 2 * 32 + 14, "same key, different pk:", cls="note", anchor="start", size=12)
    d.text(392, 30 + 3 * 32 + 12, "duplicate", cls="tc bad b", anchor="start", size=12.5)
    return d


@diagram
def parallel_backfill():
    d = Diagram("parallel-backfill", W, 222, "Backfill in parallel: each worker sorts its chunks, then the runs are merged")
    for i in range(4):
        y = 20 + i * 48
        d.card(16, y, 110, 32, f"chunks {i * 3 + 1}-{i * 3 + 3}", role="incr", size=11.5)
        d.arrow((126, y + 16), (150, y + 16))
        d.card(154, y, 96, 32, f"worker {i + 1}", role="read", size=11.5)
        d.arrow((250, y + 16), (274, y + 16))
        d.card(278, y, 96, 32, "sorted run", role="full", size=11.5)
        d.arrow((374, y + 16), (414, 110 + (y + 16 - 110) * 0.15))
    d.card(418, 94, 76, 34, "merge", size=12.5, text_cls="b")
    d.arrow((494, 111), (512, 111))
    d.rect(516, 74, 68, 74, cls="f full")
    d.text(550, 101, "index", size=12)
    d.text(550, 120, "full", size=12)
    return d


if __name__ == "__main__":
    ds = [fn() for fn in ALL]
    labels = [f"D{i:02d} · {d.name}" for i, d in enumerate(ds, 1)] if "--review" in sys.argv else None
    for nm in write(ds, OUT, labels=labels):
        print(nm)
