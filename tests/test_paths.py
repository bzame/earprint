from pathlib import Path

from earprint import paths


def test_defaults_are_siblings_of_the_repo(monkeypatch):
    monkeypatch.delenv(paths.DATA_ENV, raising=False)
    monkeypatch.delenv(paths.SITE_DATA_ENV, raising=False)
    parent = paths.REPO_ROOT.parent
    assert paths.data_dir() == parent / "earprint-data"
    assert paths.site_data_dir() == parent / "bzame-site" / "data" / "earprint"


def test_env_overrides(monkeypatch, tmp_path: Path):
    monkeypatch.setenv(paths.DATA_ENV, str(tmp_path / "export"))
    monkeypatch.setenv(paths.SITE_DATA_ENV, str(tmp_path / "out"))
    assert paths.data_dir() == tmp_path / "export"
    assert paths.site_data_dir() == tmp_path / "out"


def test_repo_root_is_this_checkout():
    assert (paths.REPO_ROOT / "pyproject.toml").is_file()
