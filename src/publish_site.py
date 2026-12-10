"""Publish the built ChartBook site (``docs/``) to GitHub Pages.

Domain D (issue #18). Not a pipeline stage: run it on purpose with
``doit publish``, which is not in ``default_tasks``, after ``doit`` has built
the site.

Before anything is pushed, every text file in ``docs/`` is checked for paths
from the machine that built it (``/Users/...``, ``/home/...``, ``C:\\Users\\...``,
or the builder's home folder). A built site can embed them, for example in a
notebook's error output, and they would show a member's username to the world.
If any is found, the script lists them and stops without pushing.

Then ``ghp-import`` commits ``docs/`` to the ``gh-pages`` branch, adds a
``.nojekyll`` file (so GitHub serves Sphinx's ``_static`` folder), and pushes
it to ``origin``. GitHub Pages must be set to serve the ``gh-pages`` branch in
the repository's settings.
"""

import re
import subprocess
import sys
from pathlib import Path

SITE_DIR = Path(__file__).resolve().parent.parent / "docs"
TEXT_SUFFIXES = {".html", ".js", ".json", ".txt", ".css", ".xml", ".ipynb", ".md"}
LOCAL_PATH = re.compile(
    r"(/Users/[^/\s\"'<>]+"  # macOS
    r"|/home/[^/\s\"'<>]+"  # Linux
    r"|[A-Za-z]:\\\\?Users\\\\?)"  # Windows, raw or JSON-escaped
)


def local_paths(site_dir=SITE_DIR, home=None):
    """Every ``(file, match)`` in ``site_dir`` that looks like a local path."""
    home = str(Path.home()) if home is None else home
    hits = []
    for path in sorted(Path(site_dir).rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        found = set(LOCAL_PATH.findall(text))
        if home and home in text:
            found.add(home)
        hits += [(path, match) for match in sorted(found)]
    return hits


def main(site_dir=SITE_DIR):
    if not (Path(site_dir) / "index.html").exists():
        raise SystemExit(f"No built site in {site_dir}: run `doit` first.")
    hits = local_paths(site_dir)
    if hits:
        for path, match in hits:
            print(f"local path {match!r} in {path.relative_to(site_dir)}")
        raise SystemExit(
            f"Not published: {len(hits)} local path(s) in the built site. "
            "Fix their source and rebuild."
        )
    subprocess.run(
        ["ghp-import", "--no-jekyll", "--push", "--force", str(site_dir)],
        check=True,
    )
    print("Published docs/ to the gh-pages branch.")


if __name__ == "__main__":
    main(*sys.argv[1:])
