"""Tests for publish_site's local-path check, on a synthetic built site."""

import pytest

import publish_site


def test_clean_site_has_no_local_paths(tmp_path):
    (tmp_path / "index.html").write_text("<a href='_static/x.css'>ok</a>")
    assert publish_site.local_paths(tmp_path, home="/Users/someone") == []


@pytest.mark.parametrize(
    "leak",
    [
        "/Users/jdoe/code/p18/_data/x.parquet",
        "/home/jdoe/p18/_output/t.html",
        r"C:\Users\jdoe\p18\_data",
        r"C:\\Users\\jdoe\\p18",
    ],
)
def test_local_paths_are_found(tmp_path, leak):
    """Mac, Linux and Windows paths are caught, raw or JSON-escaped."""
    (tmp_path / "page.html").write_text(f"<pre>Traceback: {leak}</pre>")
    assert len(publish_site.local_paths(tmp_path, home="/nowhere")) == 1


def test_home_folder_is_found_and_binary_files_are_skipped(tmp_path):
    (tmp_path / "nb.ipynb").write_text('{"text": "/opt/me/repo"}')
    (tmp_path / "img.png").write_bytes(b"/Users/jdoe")
    hits = publish_site.local_paths(tmp_path, home="/opt/me")
    assert [(p.name, m) for p, m in hits] == [("nb.ipynb", "/opt/me")]


def test_main_refuses_to_publish_a_leaky_site(tmp_path):
    (tmp_path / "index.html").write_text("/Users/jdoe/p18")
    with pytest.raises(SystemExit, match="Not published"):
        publish_site.main(tmp_path)


def test_main_refuses_without_a_built_site(tmp_path):
    with pytest.raises(SystemExit, match="No built site"):
        publish_site.main(tmp_path)
