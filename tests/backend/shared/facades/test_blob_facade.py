"""BlobFacade against a stand-in bucket: what it sends, and the plain Python errors it raises."""

from unittest.mock import MagicMock

import pytest
from google.api_core.exceptions import NotFound, PreconditionFailed
from google.cloud import storage

from backend.shared.facades.blob_facade import BlobFacade


@pytest.fixture
def blob(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """The stored file every name in the bucket resolves to."""
    client = MagicMock(spec=storage.Client)
    monkeypatch.setattr(storage, "Client", lambda project: client)
    return client.bucket.return_value.blob.return_value


@pytest.mark.parametrize("stored", [True, False])
def test_exists_reports_whether_the_file_is_stored(blob: MagicMock, stored: bool) -> None:
    blob.exists.return_value = stored
    assert BlobFacade("a-bucket").exists("a.txt") is stored


def test_put_writes_only_when_no_file_has_the_name(blob: MagicMock) -> None:
    BlobFacade("a-bucket").put("a.txt", b"hello", "text/plain")
    blob.upload_from_string.assert_called_once_with(b"hello", content_type="text/plain", if_generation_match=0)


def test_put_over_a_stored_file_raises_file_exists(blob: MagicMock) -> None:
    blob.upload_from_string.side_effect = PreconditionFailed("exists")
    with pytest.raises(FileExistsError) as error:
        BlobFacade("a-bucket").put("a.txt", b"hello", "text/plain")
    assert str(error.value) == "A file of that name is already in bucket a-bucket"


def test_delete_of_a_missing_file_raises_file_not_found(blob: MagicMock) -> None:
    blob.delete.side_effect = NotFound("missing")
    with pytest.raises(FileNotFoundError) as error:
        BlobFacade("a-bucket").delete("a.txt")
    assert str(error.value) == "No file of that name is in bucket a-bucket"
