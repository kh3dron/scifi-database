# Operations

## Prerequisites

- Node.js >= 22
- npm >= 10.9.2
- [Task](https://taskfile.dev/) (optional, for shortcuts)
- Python 3.11+ (for scripts; `build-techtree.py` uses `tomllib`)

## Taskfile Commands

All shortcuts are defined in `Taskfile.yml` at the project root.

| Command | Description |
|---------|-------------|
| `task install` | Install npm dependencies in `webapp/` |
| `task dev` | Build and serve with hot reload (localhost:8080) |
| `task build` | Build the static site to `webapp/public/` |
| `task tree` | Rebuild the tech tree explorer and `content/Tech Tree/` pages |
| `task deploy` | Build the tech tree and install it for `sfdb.home.tealgardens.com` (run on lawrence) |
| `task clean` | Remove build artifacts, cache, and node_modules |
| `task service-install` | Install and enable the systemd user service |
| `task service-status` | Check if the service is running |
| `task service-logs` | Tail the service logs |
| `task service-restart` | Restart after content changes |

## Running Manually

Without Task installed, the equivalent commands are:

```sh
cd webapp
npm install
npx quartz build --serve        # dev server on localhost:8080
npx quartz build -d ../content  # explicit content directory
```

## systemd Service

The file `webapp/scifi-database.service` defines a user-level systemd unit for running the site persistently on the local machine. It auto-restarts on failure.

```sh
# Install
ln -sf $(pwd)/webapp/scifi-database.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now scifi-database.service

# Check
systemctl --user status scifi-database.service
journalctl --user -u scifi-database.service -f
```

## CI/CD

A GitHub Actions workflow (`.github/workflows/readme_generator.yml`) runs on every push:

1. Runs `scripts/readme-generator.py` — regenerates `README.md` with current page counts, tag frequencies, and link usage stats
2. Runs `scripts/smallest-files.py` — updates `analysis/smallest-files.md` listing entries by file size (useful for finding sparse entries that need more content)
3. Runs `scripts/build-techtree.py` — regenerates `content/tech-tree.html` and `content/Tech Tree/`
4. Commits the changes back to the repo if anything changed

### Public site: scifidb.net

`.github/workflows/deploy-site.yml` builds the tech tree and publishes it to GitHub Pages on every push to `main` that touches `techtree/`, `content/`, or `scripts/build-techtree.py`. It can also be run by hand from the Actions tab. The published site is one file: `content/tech-tree.html` as `index.html`.

One-time setup, done outside the repo:

- GitHub, Settings → Pages: Source `GitHub Actions`; Custom domain `scifidb.net`; Enforce HTTPS once the certificate is issued.
- Route 53, hosted zone `scifidb.net`:
  - `scifidb.net` A: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
  - `scifidb.net` AAAA: `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153`
  - `www.scifidb.net` CNAME: `kh3dron.github.io`

## Quartz Configuration

The two main config files:

- **`webapp/quartz.config.ts`** — Plugins (markdown parsing, tag pages, search index, RSS, sitemap), theme colors/fonts, ignored patterns, locale
- **`webapp/quartz.layout.ts`** — Which components appear on each page type (content pages vs. list pages), sidebar contents, header/footer

### Enabled Plugins

**Transformers** (process markdown): FrontMatter, CreatedModifiedDate, SyntaxHighlighting, ObsidianFlavoredMarkdown, GitHubFlavoredMarkdown, TableOfContents, CrawlLinks, Description, Latex

**Filters**: RemoveDrafts

**Emitters** (generate output): AliasRedirects, ComponentResources, ContentPage, FolderPage, TagPage, ContentIndex (search + sitemap + RSS), Assets, Static, Favicon, NotFoundPage

### Page Components

Content pages (individual entries) have: breadcrumbs, title, metadata, tag list, file explorer, search, dark mode toggle, reader mode, knowledge graph, table of contents, backlinks.

List pages (tag/folder listings) have: breadcrumbs, title, metadata, file explorer, search, dark mode toggle, knowledge graph, backlinks.
