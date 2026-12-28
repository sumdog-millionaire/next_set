"""One Google Cloud Storage bucket: check, write and delete files."""

from google.api_core.exceptions import NotFound, PreconditionFailed
from google.cloud import storage

from ..config import config
from ..utils.logging import log_message
from ..utils.retry import build_retry

# One attempt with the shared failure logging; the storage SDK already retries a dropped call itself.
ONCE = build_retry(1, lambda error: False, "blob")


class BlobFacade:
    """Work with the files in one bucket without exposing the storage SDK to callers.

    Log lines name the bucket, never the file, since a file's name can identify a person.
    """

    def __init__(self, bucket: str) -> None:
        """Sign in as the Cloud Run service account when deployed, and as the developer's gcloud login locally.

        Args:
            bucket: the bucket's name, without "gs://".
        """
        self._bucket_name = bucket
        self._bucket = storage.Client(project=config.gcp_project_id).bucket(bucket)

    def _log(self, status: str, detail: str) -> None:
        """Log one step of a call to this bucket.

        Args:
            status: "started" or "completed".
            detail: the step in plain English, without the file's name.
        """
        log_message("blob_call", status=status, dependency="blob", detail=f"{detail} (bucket {self._bucket_name})")

    @ONCE
    def exists(self, name: str) -> bool:
        """Check whether a file is stored.

        Args:
            name: the file's path in the bucket, such as "reports/2026.pdf".

        Returns:
            bool: True when the bucket holds a file of that name.
        """
        self._log("started", "Checking whether a file is stored")
        found = self._bucket.blob(name).exists()
        self._log("completed", "The file is stored" if found else "The file is not stored")
        return found

    @ONCE
    def put(self, name: str, data: bytes, content_type: str) -> None:
        """Write a new file; a stored file is never replaced.

        Args:
            name: the file's path in the bucket, such as "reports/2026.pdf".
            data: the file's contents.
            content_type: the file's media type, such as "application/pdf".

        Raises:
            FileExistsError: the bucket already holds a file of that name.
        """
        file = f"a {len(data):,}-byte {content_type} file"
        self._log("started", f"Writing {file}")
        try:
            # Generation 0 means "no such file yet", so Google refuses the write when one exists.
            self._bucket.blob(name).upload_from_string(data, content_type=content_type, if_generation_match=0)
        except PreconditionFailed as error:
            raise FileExistsError(f"A file of that name is already in bucket {self._bucket_name}") from error
        self._log("completed", f"Wrote {file}")

    @ONCE
    def delete(self, name: str) -> None:
        """Delete a stored file.

        Args:
            name: the file's path in the bucket, such as "reports/2026.pdf".

        Raises:
            FileNotFoundError: the bucket holds no file of that name.
        """
        self._log("started", "Deleting a file")
        try:
            self._bucket.blob(name).delete()
        except NotFound as error:
            raise FileNotFoundError(f"No file of that name is in bucket {self._bucket_name}") from error
        self._log("completed", "Deleted a file")
