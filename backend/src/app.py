from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.database import engine, get_session
from src.exceptions import EmptyFileError, FileNotFoundError, StoredFileNotFoundError
from src.models import Alert, StoredFile
from src.schemas import AlertItem, FileItem, FileUpdate
from src.service import FileService
from src.tasks import process_file


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()


app = FastAPI(title="File exchange API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_file_service(session: AsyncSession = Depends(get_session)) -> FileService:
    return FileService(session)


Service = Annotated[FileService, Depends(get_file_service)]


@app.exception_handler(FileNotFoundError)
async def file_not_found_handler(_: Request, __: FileNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": "File not found"},
    )


@app.exception_handler(StoredFileNotFoundError)
async def stored_file_not_found_handler(_: Request, __: StoredFileNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": "Stored file not found"},
    )


@app.exception_handler(EmptyFileError)
async def empty_file_handler(_: Request, __: EmptyFileError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "File is empty"},
    )


@app.get("/files", response_model=list[FileItem])
async def list_files(service: Service) -> list[StoredFile]:
    return await service.list_files()


@app.get("/alerts", response_model=list[AlertItem])
async def list_alerts(service: Service) -> list[Alert]:
    return await service.list_alerts()


@app.post("/files", response_model=FileItem, status_code=status.HTTP_201_CREATED)
async def create_file(
    service: Service,
    title: Annotated[str, Form(min_length=1, max_length=255, pattern=r".*\S.*")],
    file: Annotated[UploadFile, File()],
) -> StoredFile:
    file_item = await service.create_file(title=title.strip(), upload=file)
    process_file.delay(file_item.id)
    return file_item


@app.get("/files/{file_id}", response_model=FileItem)
async def get_file(file_id: str, service: Service) -> StoredFile:
    return await service.get_file(file_id)


@app.patch("/files/{file_id}", response_model=FileItem)
async def update_file(file_id: str, payload: FileUpdate, service: Service) -> StoredFile:
    return await service.update_file(file_id=file_id, title=payload.title)


@app.get("/files/{file_id}/download")
async def download_file(file_id: str, service: Service) -> FileResponse:
    file_item, stored_path = await service.get_file_path(file_id)
    return FileResponse(
        path=stored_path,
        media_type=file_item.mime_type,
        filename=file_item.original_name,
    )


@app.delete("/files/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(file_id: str, service: Service) -> Response:
    await service.delete_file(file_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
