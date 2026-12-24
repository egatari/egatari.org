# egatari.org

The source of <https://egatari.org/>: the landing page, the gallery of example lessons, and the published Egatari specification.

Status: serves https://egatari.org/ since the cutover after Egatari Studio v0.6.10 (2026-11-13). egatari-spec no longer publishes Pages; it stays the source of the specification text.

## How the site is built (plan)

- `/` is the landing page, `/en/` its English version, and `/gallery/` the example lessons (in Japanese; some lessons are in English). Their source lives here.
- On main, the workflow deploys the assembled site to GitHub Pages (custom domain egatari.org). The specification is built from a pinned tag of `egatari/egatari-spec` (now `v1.0.0`), and every URL it has today is kept: `/egatari-1.0`, `/egatari-player-1.0`, `/extensions/…`, `/schema/…`, `/fixtures/…`, `/logo/…`. `https://egatari.org/schema/…` identifiers appear inside lesson files and must never move.
- The spec's own front page moves from `/` to `/spec/`.
- After the switch, egatari-spec no longer publishes Pages. It stays the source of the specification text.
- `src/` is overlaid on the spec build. It may add paths but never overwrite one the spec build serves (except `index.html`, whose spec page has moved to `/spec/`); `tools/compare-urls.py` checks this before and after assembling, and proves every old URL is byte-identical.
- The gallery is generated: edit `src/gallery/lessons.json`, run `python3 tools/build-gallery.py`, and commit both. Lesson files are not committed here: downloads link to the egatari/examples release, and 「再生」 opens `/gallery/play/?id=<id>`. The site build fetches the play-only files of the release pinned in `src/gallery/samples.lock.json`, checks every byte against it, and writes them as `/gallery/files/<id>.ega.bin` (served as `application/octet-stream`, so they never render on egatari.org). After changing `release` in lessons.json, run `python3 tools/gallery_files.py lock` and commit the lock. The player in `src/gallery/play/` (`site-play.js`, `site-play.css`) is Egatari Studio's site player, vendored as built; `BUILD.json` names the Studio commit and the SHA-256 of each file, and holds the page policy that `index.html` carries in its `<meta>`.
- The number of parts and the parts library version on the landing pages are not typed by hand: the pages carry `{{studio:…}}` placeholders, and the build fills them from the newest full release of egatari/egatari-studio (`tools/studio-stats.py`, which also says what counts as a part). The build stops if it cannot read them. After an Egatari Studio release, run the workflow on `main` again (`gh workflow run build.yml --ref main`); until then the site shows the numbers of the last build.
- Fonts are self-hosted subsets (OFL): after changing copy, run `uv run --with fonttools --with brotli python3 tools/subset-fonts.py <dir with the source TTFs>`. The site makes no third-party requests.

## License

Site content CC BY 4.0, code MIT (to be confirmed with the first content commit).
