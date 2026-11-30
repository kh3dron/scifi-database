# Tech tree

A graph of post-AGI technologies and scenarios, with each work in the vault mapped to the nodes it depicts.

## 1 Use

- Public: `https://scifidb.net`, deployed by GitHub Actions (see `docs/operations.md`).
- Served at `https://sfdb.home.tealgardens.com` (tailnet only). Also opens from disk: `content/tech-tree.html`, no server required.
- Select a work: its nodes fill in. Hover a filled node to read why it applies. Select a node: the work list narrows to that node.
- Each node carries a colored strip for its branch: AI orange, Robotics rose, Biology green, Minds teal, Economy ochre, Space blue. Branches are drawn as horizontal tracks; the order of `[branches]` in `techtree/tree.toml` is the top-to-bottom track order. A track has no named root node; its starting nodes are the nodes that nothing unlocks. The Minds track has none and starts in the second column. The colors are the `--b-*` variables at the top of `techtree/template.html`.
- Drag to pan; pinch or Ctrl+scroll to zoom. `Works` slides the list in and out. Clicking a node zooms to it and opens a card on the node with its description, plus a drawer along the bottom listing its works in columns; click the card's header or empty canvas to close both. Selecting a work opens the Details panel instead.
- In Obsidian or Quartz, browse `content/Tech Tree/`: one page per node, listing requires, unlocks, and works.
- After any edit below, run `task tree` (or `python3 scripts/build-techtree.py`).

## 2 Edit

### 2.1 Map a work to nodes

Add a `tech` list to the note's frontmatter. Values are node ids from `techtree/tree.toml`.

```yaml
---
tech:
  - upload
  - clones
---
```

### 2.2 Add a node or edge

Edit `techtree/tree.toml`.

```toml
[nodes.wireheading]
label = "Wireheading"
branch = "biology"
desc = "Direct stimulation of reward circuitry."
unlocks = []
```

- An edge is an entry in the source node's `unlocks` list.
- Set `page` when the label holds characters a filename cannot: `/ : ? " < > | # ^ [ ]`.
- Cycles are allowed. One edge per cycle is drawn right to left.

### 2.3 Add a work with no note

Add a `[[work]]` entry to `techtree/library.toml`. The explorer lists these in italics. Remove the entry once the work has a vault note; the build fails on a title present in both.

### 2.4 Write copy

- Node: `desc` (one sentence, shown on hover) and `copy` (two or three sentences, shown in Details) in `techtree/tree.toml`.
- Work: a table in any file under `techtree/annotations/`, keyed by the exact work title. `about` is the one-line premise; every other key is a node id and its value is the reason that node applies.

```toml
["Permutation City"]
about = "Software copies of people buy passage into a self-contained simulated universe."
upload = "Copies are brain scans run as software, living in rented compute."
```

The build prints `WARN:` for an annotation whose title matches no work, or whose node id is not in the work's `tech` list. Neither fails the build.

## 3 Build

- Script: `scripts/build-techtree.py`. Python 3.11+, standard library only.
- Inputs: `techtree/tree.toml`, `techtree/library.toml`, `techtree/annotations/*.toml`, `techtree/template.html`, `tech` frontmatter under `content/{Comics,Movies,Novels,Stories,TV}`.
- Outputs: `content/tech-tree.html` (self-contained, data inlined), `content/Tech Tree/*.md` (frontmatter `generated: true`; overwritten on every build; pages for removed nodes are deleted).
- The build exits non-zero on an unknown node id, a duplicate edge, or a page title that collides with an existing note.
- Layout is computed at build time: layered left to right, longest-path ranking, barycenter ordering.

## 4 Deploy

- `task deploy` (or `scripts/deploy.sh`) on lawrence: builds, then copies the page to `/opt/homebrew/var/sfdb/index.html`.
- Caddy serves that directory at `sfdb.home.tealgardens.com`; the route is in `../homelab/scripts/caddy/Caddyfile`. No process, no port.
- The site is one file. No Quartz pages are deployed.

## 5 Limits

- Mappings are editorial judgments. Entries for works whose notes are short were assigned from general knowledge of the work, or from the note text and tags only.
- Work summaries and rationales in `techtree/annotations/` were drafted by AI agents, mostly from recall, with web lookups for the obscure short fiction. Not checked against the source texts.
- UNTESTED: the Quartz build was not run; `webapp/quartz/` is absent from this checkout. The explorer does not link to Quartz note pages.
- The graph is 14 columns wide. `Fit` shows all of it at about 20% scale on a laptop.
