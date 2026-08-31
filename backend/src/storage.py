import mimetypes
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from src.config import settings
from src.exceptions import EmptyFileError, StoredFileNotFoundError


CHUNK_SIZE = 1024 * 1024


class LocalFileStorage:
    def __init__(self, root: Path = settings.storage_dir) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    async def save(self, upload: UploadFile) -> tuple[str, str, int]:
        file_id = str(uuid4())
        # The original name is metadata, never part of a server-side path.
        stored_name = file_id
        path = self.root / stored_name
        size = 0

        try:
            with path.open("wb") as destination:
                while chunk := await upload.read(CHUNK_SIZE):
                    destination.write(chunk)
                    size += len(chunk)
        except BaseException:
            path.unlink(missing_ok=True)
            raise
        finally:
            await upload.close()

        if size == 0:
            path.unlink(missing_ok=True)
            raise EmptyFileError
        return file_id, stored_name, size

    def path_for(self, stored_name: str) -> Path:
        path = self.root / stored_name
        if not path.is_file():
            raise StoredFileNotFoundError
        return path

    def delete(self, stored_name: str) -> None:
        (self.root / stored_name).unlink(missing_ok=True)


def detect_mime_type(upload: UploadFile, stored_name: str) -> str:
    return (
        upload.content_type
        or mimetypes.guess_type(upload.filename or stored_name)[0]
        or "application/octet-stream"
    )


storage = LocalFileStorage()
