import hashlib
from pathlib import Path

import httpx
import pytest

from olist_funnel.datasets import RAW_FILES, RawFile
from olist_funnel.download import ChecksumError, download_all

CONTENT = b"order_id,customer_id\no1,c1\n"
GOOD = RawFile("orders.csv", "orders", hashlib.sha256(CONTENT).hexdigest())


def client_serving(body: bytes, calls: list[str]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(200, content=body)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_downloads_and_verifies_a_file(tmp_path: Path) -> None:
    calls: list[str] = []
    paths = download_all(
        tmp_path, "https://mirror.test/files", [GOOD], client_serving(CONTENT, calls)
    )
    assert paths == [tmp_path / "orders.csv"]
    assert paths[0].read_bytes() == CONTENT
    assert calls == ["https://mirror.test/files/orders.csv"]


def test_skips_files_that_are_already_valid(tmp_path: Path) -> None:
    (tmp_path / "orders.csv").write_bytes(CONTENT)
    calls: list[str] = []
    download_all(tmp_path, "https://mirror.test", [GOOD], client_serving(CONTENT, calls))
    assert calls == []


def test_rejects_a_file_with_the_wrong_checksum(tmp_path: Path) -> None:
    with pytest.raises(ChecksumError):
        download_all(tmp_path, "https://mirror.test", [GOOD], client_serving(b"tampered", []))
    assert list(tmp_path.iterdir()) == []


def test_registry_covers_eight_distinct_tables() -> None:
    assert len({f.table for f in RAW_FILES}) == 8
    assert all(len(f.sha256) == 64 for f in RAW_FILES)
