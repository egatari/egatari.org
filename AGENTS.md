# AGENTS.md — egatari.org

Rules for anyone, human or AI agent, changing this repository. How the site is assembled is in [README.md](README.md).

- `main` is production: every push to `main` deploys https://egatari.org/. Work on a branch and open a pull request; the build (without deploy) runs on every branch.
- The specification comes from a pinned tag of egatari/egatari-spec (`SPEC_TAG` in `.github/workflows/build.yml`; move the `workflow_dispatch` default with it). `tools/compare-urls.py` proves that every URL of the specification build is still served with the same bytes: `src/` may add paths, never take one (except `index.html`). `https://egatari.org/schema/…` must never move.
- The gallery is generated: edit `src/gallery/lessons.json`, run `python3 tools/build-gallery.py`, and commit both. After changing `release`, run `python3 tools/gallery_files.py lock` and commit the lock. A new sample names its section, group and, for a class lesson, its subject (see `grouping` in lessons.json).
- `src/gallery/play/` is Egatari Studio's site player, copied as built; `BUILD.json` names the Studio commit and each file's SHA-256. Do not edit it by hand.
- Check the play pages with `python3 tools/gallery_files.py fetch <site dir>` and `node tools/test-gallery-play.mjs <site dir>`. The wording follows Egatari Studio's glossary (`docs/terms.md`; checked in CI, exceptions in `tools/terms-allow.site.json`).
- The site makes no third-party requests: fonts are self-hosted subsets, and no outside scripts or analytics are added.
- Samples use fictional names (A City, B Trading). Commit messages end with `Co-Authored-By:` lines only; no links to AI sessions or to private trackers.
