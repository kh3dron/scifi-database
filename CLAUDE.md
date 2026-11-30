# scifi-database

## Sites

- Dev: `https://sfdb.home.tealgardens.com` (tailnet only). Updated by `scripts/deploy.sh` (`task deploy`) on lawrence. Use it to check work in progress; it does not require a commit.
- Public: `https://scifidb.net` (GitHub Pages). Updated only by `.github/workflows/deploy-site.yml` on push to `main`.

RULE: iterate on the dev site. Changes reach the public site when they are committed and pushed to `main`; do not push to preview a change.

Detail: `docs/tech-tree.md`, `docs/operations.md`.
