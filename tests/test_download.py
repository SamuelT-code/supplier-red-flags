import hashlib
import json

import pytest

import download


def sources(tmp_path, body=b"a,b\n1,2\n"):
    s = {"files": [{"path": "x/one.csv", "url": "https://example.org/one.csv", "sha256": hashlib.sha256(body).hexdigest()}]}
    (tmp_path / "SOURCES.json").write_text(json.dumps(s))
    return tmp_path


def test_downloads_once_and_checks_the_content(tmp_path):
    folder, asked = sources(tmp_path), []
    get = lambda url: asked.append(url) or b"a,b\n1,2\n"
    download.fetch(folder, get)
    download.fetch(folder, get)
    assert asked == ["https://example.org/one.csv"]
    assert (folder / "raw/x/one.csv").read_bytes() == b"a,b\n1,2\n"


def test_a_changed_file_is_not_kept(tmp_path):
    folder = sources(tmp_path)
    with pytest.raises(SystemExit, match="one.csv"):
        download.fetch(folder, lambda url: b"something newer")
    assert not (folder / "raw/x/one.csv").exists()


def test_data_gov_sg_files_are_asked_for_through_its_api():
    answers = {f"{download.API}/d_1/poll-download": b'{"data": {"url": "https://s3/file"}}', "https://s3/file": b"content"}
    assert download.http_get("data.gov.sg:d_1", raw=answers.__getitem__, sleep=lambda s: None) == b"content"
