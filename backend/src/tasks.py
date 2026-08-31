import asyncio
from pathlib import Path

from celery import Celery
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.database import session_factory
from src.models import Alert, StoredFile


celery_app = Celery("file_tasks", broker=settings.redis_url, backend=settings.redis_url)
_worker_loop: asyncio.AbstractEventLoop | None = None


def scan_reasons(file_item: StoredFile) -> list[str]:
    reasons: list[str] = []
    extension = Path(file_item.original_name).suffix.lower()

    if extension in {".exe", ".bat", ".cmd", ".sh", ".js"}:
        reasons.append(f"suspicious extension {extension}")
    if file_item.size > 10 * 1024 * 1024:
        reasons.append("file is larger than 10 MB")
    if extension == ".pdf" and file_item.mime_type not in {
        "application/pdf",
        "application/octet-stream",
    }:
        reasons.append("pdf extension does not match mime type")
    return reasons


def extract_metadata(file_item: StoredFile, stored_path: Path) -> dict[str, object]:
    metadata: dict[str, object] = {
        "extension": Path(file_item.original_name).suffix.lower(),
        "size_bytes": file_item.size,
        "mime_type": file_item.mime_type,
    }
    if file_item.mime_type.startswith("text/"):
        content = stored_path.read_text(encoding="utf-8", errors="ignore")
        metadata.update(line_count=len(content.splitlines()), char_count=len(content))
    elif file_item.mime_type == "application/pdf":
        content = stored_path.read_bytes()
        metadata["approx_page_count"] = max(content.count(b"/Type /Page"), 1)
    return metadata


async def run_processing_pipeline(file_id: str) -> None:
    async with session_factory() as session:
        file_item = await session.get(StoredFile, file_id)
        if file_item is None:
            return

        await _scan_file(session, file_item)
        await _extract_metadata(session, file_item)
        await _create_alert(session, file_item)


async def _scan_file(session: AsyncSession, file_item: StoredFile) -> None:
    file_item.processing_status = "processing"
    reasons = scan_reasons(file_item)
    file_item.scan_status = "suspicious" if reasons else "clean"
    file_item.scan_details = ", ".join(reasons) if reasons else "no threats found"
    file_item.requires_attention = bool(reasons)
    await session.commit()


async def _extract_metadata(session: AsyncSession, file_item: StoredFile) -> None:
    stored_path = settings.storage_dir / file_item.stored_name
    if not stored_path.is_file():
        file_item.processing_status = "failed"
        file_item.scan_status = file_item.scan_status or "failed"
        file_item.scan_details = "stored file not found during metadata extraction"
    else:
        file_item.metadata_json = extract_metadata(file_item, stored_path)
        file_item.processing_status = "processed"
    await session.commit()


async def _create_alert(session: AsyncSession, file_item: StoredFile) -> None:
    if file_item.processing_status == "failed":
        alert = Alert(file_id=file_item.id, level="critical", message="File processing failed")
    elif file_item.requires_attention:
        alert = Alert(
            file_id=file_item.id,
            level="warning",
            message=f"File requires attention: {file_item.scan_details}",
        )
    else:
        alert = Alert(file_id=file_item.id, level="info", message="File processed successfully")
    session.add(alert)
    await session.commit()


def run_in_worker_loop(coroutine: object) -> None:
    global _worker_loop
    if _worker_loop is None or _worker_loop.is_closed():
        _worker_loop = asyncio.new_event_loop()
    _worker_loop.run_until_complete(coroutine)


@celery_app.task
def process_file(file_id: str) -> None:
    run_in_worker_loop(run_processing_pipeline(file_id))
