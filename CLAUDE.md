# scifi-database

## Sites

- Dev: `https://sfdb.home.tealgardens.com` (tailnet only). Updated by `scripts/deploy.sh` (`task deploy`) on lawrence. Use it to check work in progress; it does not require a commit.
- Public: `https://scifidb.net` (GitHub Pages). Updated only by `.github/workflows/deploy-site.yml` on push to `main`.

RULE: after each completed change, deploy to the dev site, check it there, then commit and push to `main` without asking. The push publishes to the public site. Hold the push only when the user says to, or when the dev check fails.

Detail: `docs/tech-tree.md`, `docs/operations.md`.
