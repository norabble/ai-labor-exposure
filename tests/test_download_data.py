"""Tests for download_data's competing-model fetch: a bad payload warns and is never written."""

import io
import zipfile

import pytest
import requests

import download_data


class _FakeResponse:
    def __init__(self, content: bytes):
        self.content = content

    def raise_for_status(self):
        return None


def _zip_bytes() -> bytes:
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as archive:
        archive.writestr("member.dta", b"fixture")
    return zip_buffer.getvalue()


def _point_sources_at(monkeypatch, tmp_path, payloads_by_url: dict[str, bytes]) -> dict[str, str]:
    output_paths = {
        "https://example.test/tasks.zip": str(tmp_path / "occ1990dd_task_alm.zip"),
        "https://example.test/aioe.xlsx": str(tmp_path / "AIOE_DataAppendix.xlsx"),
    }
    monkeypatch.setattr(download_data, "COMPETING_MODEL_SOURCES", list(output_paths.items()))
    monkeypatch.setattr(download_data.requests, "get", lambda source_url, timeout: _FakeResponse(payloads_by_url[source_url]))
    return output_paths


def test_html_error_page_with_status_200_warns_and_is_not_written(monkeypatch, tmp_path):
    error_page = b"<html><body>Rate limited</body></html>"
    output_paths = _point_sources_at(
        monkeypatch, tmp_path, {"https://example.test/tasks.zip": error_page, "https://example.test/aioe.xlsx": error_page}
    )

    with pytest.warns(UserWarning) as recorded:
        saved_paths = download_data.download_competing_models()

    messages = " ".join(str(warning.message) for warning in recorded)
    assert "tasks.zip" in messages and "aioe.xlsx" in messages
    assert saved_paths == []
    for output_path in output_paths.values():
        assert not (tmp_path / output_path).exists()


def test_valid_zip_payloads_are_written(monkeypatch, tmp_path):
    output_paths = _point_sources_at(
        monkeypatch, tmp_path, {"https://example.test/tasks.zip": _zip_bytes(), "https://example.test/aioe.xlsx": _zip_bytes()}
    )

    saved_paths = download_data.download_competing_models()

    assert saved_paths == list(output_paths.values())
    assert zipfile.is_zipfile(output_paths["https://example.test/tasks.zip"])


def test_request_failure_still_warns_and_continues(monkeypatch, tmp_path):
    _point_sources_at(monkeypatch, tmp_path, {})

    def refuse(source_url, timeout):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(download_data.requests, "get", refuse)
    with pytest.warns(UserWarning, match="offline"):
        assert download_data.download_competing_models() == []
