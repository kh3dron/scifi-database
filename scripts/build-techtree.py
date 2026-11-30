#!/usr/bin/env python3
"""Build the tech tree explorer and vault pages.

Inputs:  techtree/tree.toml, techtree/library.toml, techtree/links.toml, techtree/annotations/*.toml,
         techtree/template.html,
         `tech:` frontmatter lists in content/{Comics,Movies,Novels,Stories,TV}
Outputs: content/tech-tree.html, content/Tech Tree/*.md

Requires Python 3.11+ (tomllib). No third-party packages.
"""
import hashlib
import json
import re
import sys
import textwrap
import tomllib
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
SRC = ROOT / "techtree"
PAGES = CONTENT / "Tech Tree"
MEDIA = {"Comics": "Comic", "Movies": "Movie", "Novels": "Novel", "Stories": "Story", "TV": "TV"}

NODE_W, WRAP, LINE_H, PAD_Y = 196, 21, 15, 8
GAP_X, GAP_Y, DUMMY_H, MARGIN = 56, 10, 6, 16
LANE_HEAD, LANE_GAP = 22, 14

TAG_RE = re.compile(r"#[A-Za-z][\w-]*(?:/[\w-]+)*")


def fail(msg):
    sys.exit(f"build-techtree: {msg}")


def split_frontmatter(text):
    if not text.startswith("---\n"):
        return "", text
    m = re.search(r"\n---[ \t]*(\n|$)", text[3:])
    if not m:
        return "", text
    return text[4 : 3 + m.start() + 1], text[3 + m.end() :]


def fm_scalar(fm, key):
    m = re.search(rf"^{key}:[ \t]*(.*)$", fm, re.M | re.I)
    if not m:
        return None
    v = m.group(1).strip().strip("\"'")
    v = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", v)
    return v or None


def fm_list(fm, key):
    m = re.search(rf"^{key}:[ \t]*(.*)$", fm, re.M)
    if not m:
        return []
    inline = m.group(1).strip()
    if inline.startswith("["):
        return [x.strip().strip("\"'") for x in inline.strip("[]").split(",") if x.strip()]
    out = []
    for line in fm[m.end() :].lstrip("\n").split("\n"):
        item = re.match(r"^\s+-\s+(.+?)\s*$", line)
        if not item:
            break
        out.append(item.group(1).strip("\"'"))
    return out


def load_links(nodes, works):
    links = tomllib.loads((SRC / "links.toml").read_text(encoding="utf-8"))
    for nid, title in links.get("wikipedia", {}).items():
        if nid not in nodes:
            fail(f"links.toml: wikipedia entry for unknown node {nid!r}")
        page, _, frag = title.partition("#")
        url = "https://en.wikipedia.org/wiki/" + quote(page.replace(" ", "_"))
        nodes[nid]["wiki"] = url + ("#" + quote(frag.replace(" ", "_")) if frag else "")
    book = lambda i: f"https://www.goodreads.com/book/show/{i}"
    find = lambda q: "https://www.goodreads.com/search?q=" + quote(q)
    titles = {w["title"] for w in works}
    for table in ("goodreads", "goodreads_search"):
        for t in links.get(table, {}):
            if t not in titles:
                print(f"WARN: links.toml [{table}]: no work titled {t!r}")
    for w in works:
        t, c = w["title"], w["collection"]
        if t in links.get("goodreads", {}):
            w["gr"] = [book(links["goodreads"][t]), "Goodreads"]
        elif t in links.get("goodreads_search", {}):
            w["gr"] = [find(links["goodreads_search"][t]), "Search Goodreads"]
        elif c in links.get("goodreads_collection", {}):
            w["gr"] = [book(links["goodreads_collection"][c]), "Collection on Goodreads"]
        elif c in links.get("goodreads_collection_search", {}):
            w["gr"] = [find(links["goodreads_collection_search"][c]), "Search Goodreads for the collection"]
        else:
            w["gr"] = None


def load_tree():
    tree = tomllib.loads((SRC / "tree.toml").read_text(encoding="utf-8"))
    nodes, branches = tree["nodes"], tree["branches"]
    for nid, n in nodes.items():
        if n["branch"] not in branches:
            fail(f"node {nid}: unknown branch {n['branch']!r}")
        for u in n.get("unlocks", []):
            if u not in nodes:
                fail(f"node {nid}: unlocks unknown node {u!r}")
    edges = [(nid, u) for nid, n in nodes.items() for u in n.get("unlocks", [])]
    if len(set(edges)) != len(edges):
        fail("duplicate edge in tree.toml")
    return nodes, branches, edges


def load_works(nodes):
    works, errors = [], []
    for folder, medium in MEDIA.items():
        for path in sorted((CONTENT / folder).rglob("*.md")):
            fm, body = split_frontmatter(path.read_text(encoding="utf-8"))
            rel = path.relative_to(CONTENT).with_suffix("")
            tech = fm_list(fm, "tech")
            errors += [f"{rel}: unknown node {t!r}" for t in tech if t not in nodes]
            body = re.sub(r"```.*?```", "", body, flags=re.S)
            tags = sorted({t[1:] for t in TAG_RE.findall(body)})
            rate = fm_scalar(fm, "rate")
            works.append(
                {
                    "title": path.stem,
                    "medium": medium,
                    "collection": rel.parent.name if len(rel.parts) > 2 else None,
                    "author": fm_scalar(fm, "author"),
                    "year": None,
                    "rate": int(rate) if rate and rate.isdigit() else None,
                    "tags": tags,
                    "tech": tech,
                    "path": rel.as_posix(),
                }
            )
    vault_titles = {w["title"].lower() for w in works}
    library = tomllib.loads((SRC / "library.toml").read_text(encoding="utf-8")).get("work", [])
    for w in library:
        errors += [f"library {w['title']}: unknown node {t!r}" for t in w["tech"] if t not in nodes]
        if w["title"].lower() in vault_titles:
            errors.append(f"library {w['title']}: a vault note with this title exists; remove the library entry")
        works.append(
            {
                "title": w["title"],
                "medium": w["medium"],
                "collection": None,
                "author": w.get("author"),
                "year": w.get("year"),
                "rate": None,
                "tags": [],
                "tech": w["tech"],
                "path": None,
            }
        )
    if errors:
        fail("\n  " + "\n  ".join(errors))
    works.sort(key=lambda w: re.sub(r"^(the|a|an) ", "", w["title"].lower()))
    notes, warnings = {}, []
    for path in sorted((SRC / "annotations").glob("*.toml")):
        for title, entry in tomllib.loads(path.read_text(encoding="utf-8")).items():
            if title in notes:
                warnings.append(f"{path.name}: {title!r} annotated in more than one file")
            notes[title] = (path.name, entry)
    by_title = {w["title"]: w for w in works}
    for title, (src, _) in notes.items():
        if title not in by_title:
            warnings.append(f"{src}: no work titled {title!r}")
    for i, w in enumerate(works):
        w["id"] = i
        src, entry = notes.get(w["title"], ("", {}))
        w["about"] = entry.get("about")
        w["why"] = {k: v for k, v in entry.items() if k in w["tech"]}
        for k in entry:
            if k != "about" and k not in w["tech"]:
                warnings.append(f"{src}: {w['title']!r} has a rationale for {k!r}, which is not in its tech list")
    for line in warnings:
        print(f"WARN: {line}", file=sys.stderr)
    return works


# ---------------------------------------------------------------- layout


def crossings(upper, lower, links):
    pos = {v: i for i, v in enumerate(lower)}
    seq = [pos[b] for a in upper for b in sorted(links.get(a, ()), key=pos.get)]
    count = 0
    for i, a in enumerate(seq):
        for b in seq[i + 1 :]:
            count += a > b
    return count


def isotonic(desired, weights):
    blocks = []
    for d, w in zip(desired, weights):
        blocks.append([d * w, w, 1])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
            s, w2, n = blocks.pop()
            blocks[-1][0] += s
            blocks[-1][1] += w2
            blocks[-1][2] += n
    out = []
    for s, w, n in blocks:
        out += [s / w] * n
    return out


def layout(nodes, edges, branch_ids):
    order_ids = list(nodes)
    lane = {n: branch_ids.index(nodes[n]["branch"]) for n in order_ids}
    adj = {n: [] for n in order_ids}
    for u, v in edges:
        adj[u].append(v)

    state, back = {}, set()

    def dfs(u):
        state[u] = 1
        for v in adj[u]:
            if state.get(v) == 1:
                back.add((u, v))
            elif v not in state:
                dfs(v)
        state[u] = 2

    for n in order_ids:
        if n not in state:
            dfs(n)

    dag = [((v, u) if (u, v) in back else (u, v), (u, v)) for u, v in edges]
    preds = {n: [] for n in order_ids}
    for (a, b), _ in dag:
        preds[b].append(a)
    rank = {}

    def rank_of(n):
        if n not in rank:
            rank[n] = 1 + max((rank_of(p) for p in preds[n]), default=-1)
        return rank[n]

    for n in order_ids:
        rank_of(n)

    height = {n: 2 * PAD_Y + LINE_H * len(wrap(nodes[n]["label"])) for n in order_ids}
    layers = [[] for _ in range(max(rank.values()) + 1)]
    for n in order_ids:
        layers[rank[n]].append(n)

    down, up, chains = {}, {}, {}
    for (a, b), orig in dag:
        chain = [a]
        for r in range(rank[a] + 1, rank[b]):
            d = f"__{a}__{b}__{r}"
            height[d] = DUMMY_H
            lane[d] = round(lane[a] + (lane[b] - lane[a]) * (r - rank[a]) / (rank[b] - rank[a]))
            layers[r].append(d)
            chain.append(d)
        chain.append(b)
        chains[orig] = chain
        for x, y in zip(chain, chain[1:]):
            down.setdefault(x, []).append(y)
            up.setdefault(y, []).append(x)

    for layer in layers:
        layer.sort(key=lane.get)

    def total(ls):
        return sum(crossings(ls[i], ls[i + 1], down) for i in range(len(ls) - 1))

    best, best_score = [l[:] for l in layers], total(layers)
    for sweep in range(40):
        forward = sweep % 2 == 0
        idx = range(1, len(layers)) if forward else range(len(layers) - 2, -1, -1)
        for i in idx:
            ref = layers[i - 1] if forward else layers[i + 1]
            links = up if forward else down
            pos = {v: k for k, v in enumerate(ref)}
            cur = {v: k for k, v in enumerate(layers[i])}

            def bary(v):
                ns = [pos[x] for x in links.get(v, ())]
                return (sum(ns) / len(ns) if ns else cur[v] * len(ref) / max(len(layers[i]), 1), cur[v])

            layers[i].sort(key=lambda v: (lane[v],) + bary(v))
        for i in range(len(layers)):
            improved = True
            while improved:
                improved = False
                for k in range(len(layers[i]) - 1):
                    if lane[layers[i][k]] != lane[layers[i][k + 1]]:
                        continue

                    def local(l):
                        c = 0
                        if i > 0:
                            c += crossings(layers[i - 1], l, down)
                        if i < len(layers) - 1:
                            c += crossings(l, layers[i + 1], down)
                        return c

                    swapped = layers[i][:]
                    swapped[k], swapped[k + 1] = swapped[k + 1], swapped[k]
                    if local(swapped) < local(layers[i]):
                        layers[i] = swapped
                        improved = True
        score = total(layers)
        if score < best_score:
            best, best_score = [l[:] for l in layers], score
    layers = best

    groups = [[[v for v in layer if lane[v] == l] for l in range(len(branch_ids))] for layer in layers]

    def stack(g):
        return sum(height[v] for v in g) + GAP_Y * (len(g) - 1) if g else 0

    band_h = [max(stack(gs[l]) for gs in groups) for l in range(len(branch_ids))]
    band_top, cursor = [], MARGIN
    for l, h in enumerate(band_h):
        band_top.append(cursor + LANE_HEAD)
        cursor += LANE_HEAD + h + LANE_GAP
    total_h = cursor - LANE_GAP + MARGIN

    y = {}
    for gs in groups:
        for l, g in enumerate(gs):
            c = band_top[l] + (band_h[l] - stack(g)) / 2
            for v in g:
                y[v] = c + height[v] / 2
                c += height[v] + GAP_Y

    def place(g, l, links):
        if not g:
            return
        offs, acc = [], 0
        for k, v in enumerate(g):
            if k:
                acc += (height[g[k - 1]] + height[v]) / 2 + GAP_Y
            offs.append(acc)
        desired, weights = [], []
        for v, off in zip(g, offs):
            ns = [y[x] for x in links.get(v, ())]
            desired.append((sum(ns) / len(ns) if ns else y[v]) - off)
            weights.append(len(ns) + (4 if v.startswith("__") and ns else 0) or 0.01)
        z = isotonic(desired, weights)
        slack = band_h[l] - stack(g)
        spread = z[-1] - z[0]
        if spread > slack:
            z = [z[0] + (q - z[0]) * (slack / spread if spread else 0) for q in z]
        lo = band_top[l] + height[g[0]] / 2
        hi = band_top[l] + band_h[l] - height[g[-1]] / 2 - offs[-1]
        shift = max(lo - z[0], 0) if z[0] < lo else min(hi - (z[-1]), 0) if z[-1] > hi else 0
        for v, q, off in zip(g, z, offs):
            y[v] = q + shift + off

    both = {v: up.get(v, []) + down.get(v, []) for v in y}
    for _ in range(12):
        for gs in groups[1:]:
            for l, g in enumerate(gs):
                place(g, l, up)
        for gs in reversed(groups[:-1]):
            for l, g in enumerate(gs):
                place(g, l, down)
    for _ in range(4):
        for gs in groups:
            for l, g in enumerate(gs):
                place(g, l, both)
    for v in y:
        y[v] = round(y[v], 1)
    x = {v: MARGIN + r * (NODE_W + GAP_X) for r, layer in enumerate(layers) for v in layer}

    out_edges = []
    for (u, v), chain in chains.items():
        d = f"M{x[chain[0]] + NODE_W},{y[chain[0]]}"
        for a, b in zip(chain, chain[1:]):
            x0, x1 = x[a] + NODE_W, x[b]
            mid = (x0 + x1) / 2
            d += f"C{mid},{y[a]} {mid},{y[b]} {x1},{y[b]}"
            if b.startswith("__"):
                d += f"H{x1 + NODE_W}"
        out_edges.append({"u": u, "v": v, "d": d, "rev": chain[0] != u})

    return {
        "pos": {n: {"x": x[n], "y": round(y[n] - height[n] / 2, 1), "h": height[n]} for n in order_ids},
        "edges": out_edges,
        "width": MARGIN * 2 + len(layers) * (NODE_W + GAP_X) - GAP_X,
        "height": round(total_h),
        "lanes": [{"id": b, "y0": band_top[l] - LANE_HEAD, "y1": band_top[l] + band_h[l]} for l, b in enumerate(branch_ids)],
        "crossings": best_score,
    }


def wrap(label):
    return textwrap.wrap(label, WRAP, break_long_words=False) or [label]


# ---------------------------------------------------------------- vault pages


def page_title(node):
    title = node.get("page", node["label"])
    if re.search(r'[\\/:*?"<>|#^\[\]]', title):
        fail(f"node label {title!r} cannot be a filename; set `page` in tree.toml")
    return title


def write_pages(nodes, branches, edges, works):
    PAGES.mkdir(exist_ok=True)
    titles = {nid: page_title(n) for nid, n in nodes.items()}
    taken = {p.stem.lower() for p in CONTENT.rglob("*.md") if PAGES not in p.parents}
    for nid, t in titles.items():
        if t.lower() in taken:
            fail(f"node {nid}: page title {t!r} collides with an existing note; set `page` in tree.toml")

    def link(nid):
        return f"[[Tech Tree/{titles[nid]}|{nodes[nid]['label']}]]"

    def work_link(w):
        return f"[[{w['path']}|{w['title']}]]"

    written = set()
    for nid, n in nodes.items():
        requires = [u for u, v in edges if v == nid]
        unlocks = [v for u, v in edges if u == nid]
        mine = [w for w in works if nid in w["tech"]]
        noted = [w for w in mine if w["path"]]
        refs = [w for w in mine if not w["path"]]
        lines = [
            "---",
            f'title: "{n["label"]}"',
            "generated: true",
            f"branch: {branches[n['branch']]}",
            "---",
            "",
            n["desc"] + (" " + n["copy"] if n.get("copy") else ""),
            "",
            f"- Branch: {branches[n['branch']]}",
            f"- Requires: {', '.join(map(link, requires)) or 'none'}",
            f"- Unlocks: {', '.join(map(link, unlocks)) or 'none'}",
            "",
            f"## Works ({len(noted)})",
            "",
        ]
        for w in noted:
            why = w["why"].get(nid)
            lines.append(f"- {work_link(w)} ({w['medium']})" + (f": {why}" if why else ""))
        if refs:
            lines += ["", f"## Reference works without a note ({len(refs)})", ""]
            for w in refs:
                by = ", ".join(str(v) for v in (w["author"], w["year"]) if v)
                why = w["why"].get(nid)
                lines.append(f"- {w['title']} ({w['medium']}{'; ' + by if by else ''})" + (f": {why}" if why else ""))
        lines += ["", "NOTE: generated by `scripts/build-techtree.py` from `techtree/tree.toml`. Edits here are overwritten.", ""]
        path = PAGES / f"{titles[nid]}.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        written.add(path)

    mermaid = ["flowchart LR"]
    for nid, n in nodes.items():
        label = n["label"].replace('"', "'")
        mermaid.append(f'    {nid.replace("-", "_")}["{label}"]')
    for u, v in edges:
        mermaid.append(f'    {u.replace("-", "_")} --> {v.replace("-", "_")}')
    index = [
        "---",
        "title: Tech Tree",
        "generated: true",
        "---",
        "",
        "Post-AGI technologies and scenarios, and the works that depict each one.",
        "",
        "- Interactive explorer: [tech-tree.html](../tech-tree.html)",
        "- Source: `techtree/tree.toml`",
        "",
    ]
    for bid, bname in branches.items():
        index += [f"## {bname}", ""]
        for nid, n in nodes.items():
            if n["branch"] == bid:
                count = sum(nid in w["tech"] for w in works)
                index.append(f"- {link(nid)} ({count}): {n['desc']}")
        index.append("")
    index += ["## Graph", "", "```mermaid", *mermaid, "```", ""]
    path = PAGES / "index.md"
    path.write_text("\n".join(index), encoding="utf-8")
    written.add(path)

    for stale in PAGES.glob("*.md"):
        if stale not in written and "generated: true" in stale.read_text(encoding="utf-8")[:400]:
            stale.unlink()
    return titles


def main():
    nodes, branches, edges = load_tree()
    works = load_works(nodes)
    load_links(nodes, works)
    lay = layout(nodes, edges, list(branches))
    titles = write_pages(nodes, branches, edges, works)

    data = {
        "branches": branches,
        "nodes": [
            {
                "id": nid,
                "label": n["label"],
                "lines": wrap(n["label"]),
                "branch": n["branch"],
                "desc": n["desc"],
                "copy": n.get("copy"),
                "wiki": n.get("wiki"),
                "page": f"Tech Tree/{titles[nid]}",
                **lay["pos"][nid],
            }
            for nid, n in nodes.items()
        ],
        "edges": lay["edges"],
        "lanes": lay["lanes"],
        "works": works,
        "size": {"w": lay["width"], "h": lay["height"], "nodeW": NODE_W, "lineH": LINE_H, "padY": PAD_Y},
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    data["rev"] = hashlib.sha1(blob.encode()).hexdigest()[:7]
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True).replace("</", "<\\/")
    template = (SRC / "template.html").read_text(encoding="utf-8")
    if "/*__DATA__*/" not in template:
        fail("template.html: missing /*__DATA__*/ placeholder")
    (CONTENT / "tech-tree.html").write_text(template.replace("/*__DATA__*/", blob), encoding="utf-8")

    mapped = sum(bool(w["tech"]) for w in works)
    print(
        f"nodes {len(nodes)}  edges {len(edges)}  crossings {lay['crossings']}  "
        f"works {len(works)}  mapped {mapped}  rev {data['rev']}"
    )


if __name__ == "__main__":
    main()
