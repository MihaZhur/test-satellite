from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from src.exceptions import FileNotFoundError
from src.models import Alert, StoredFile
from src.repositories import AlertRepository, FileRepository
from src.storage import LocalFileStorage, detect_mime_type, storage


class FileService:
    def __init__(
        self,
        session: AsyncSession,
        file_storage: LocalFileStorage = storage,
    ) -> None:
        self.session = session
        self.files = FileRepository(session)
        self.alerts = AlertRepository(session)
        self.storage = file_storage

    async def list_files(self) -> list[StoredFile]:
        return await self.files.list()

    async def list_alerts(self) -> list[Alert]:
        return await self.alerts.list()

    async def get_file(self, file_id: str) -> StoredFile:
        file_item = await self.files.get(file_id)
        if file_item is None:
            raise FileNotFoundError
        return file_item

    async def create_file(self, title: str, upload: UploadFile) -> StoredFile:
        original_name = upload.filename
        file_id, stored_name, size = await self.storage.save(upload)
        file_item = StoredFile(
            id=file_id,
            title=title,
            original_name=original_name or stored_name,
            stored_name=stored_name,
            mime_type=detect_mime_type(upload, stored_name),
            size=size,
            processing_status="uploaded",
        )
        self.files.add(file_item)
        try:
            await self.session.commit()
            await self.session.refresh(file_item)
        except BaseException:
            await self.session.rollback()
            self.storage.delete(stored_name)
            raise
        return file_item

    async def update_file(self, file_id: str, title: str) -> StoredFile:
        file_item = await self.get_file(file_id)
        file_item.title = title
        await self.session.commit()
        await self.session.refresh(file_item)
        return file_item

    async def delete_file(self, file_id: str) -> None:
        file_item = await self.get_file(file_id)
        stored_name = file_item.stored_name
        await self.files.delete(file_item)
        await self.session.commit()
        self.storage.delete(stored_name)

    async def get_file_path(self, file_id: str) -> tuple[StoredFile, Path]:
        file_item = await self.get_file(file_id)
        return file_item, self.storage.path_for(file_item.stored_name)
