import logging
import os
from pathlib import Path
from uuid import UUID, uuid4

from app.core.config import settings


logger = logging.getLogger(__name__)


class LocalStorage:
    def __init__(self, root: Path | None = None):
        self.root = (root or settings.upload_dir).resolve()

    def _company_directory(self, company_id: int) -> Path:
        directory = (self.root / f"company_{company_id}").resolve()
        if directory.parent != self.root:
            raise ValueError("Invalid company storage directory")
        return directory

    def save(self, company_id: int, document_id: UUID, content: bytes) -> str:
        directory = self._company_directory(company_id)
        directory.mkdir(parents=True, exist_ok=True)
        filename = f"{document_id}.pdf"
        destination = directory / filename
        temporary = directory / f".{uuid4()}.tmp"
        try:
            with temporary.open("xb") as file_obj:
                file_obj.write(content)
                file_obj.flush()
                os.fsync(file_obj.fileno())
            os.replace(temporary, destination)
        except OSError:
            temporary.unlink(missing_ok=True)
            logger.exception("Could not save uploaded document for company %s", company_id)
            raise
        return f"company_{company_id}/{filename}"

    def get_path(self, company_id: int, stored_filename: str) -> Path:
        try:
            document_id = UUID(stored_filename.removesuffix(".pdf"))
        except ValueError as exc:
            raise ValueError("Invalid stored document filename") from exc
        expected_name = f"{document_id}.pdf"
        if stored_filename != expected_name:
            raise ValueError("Invalid stored document filename")
        path = (self._company_directory(company_id) / expected_name).resolve()
        if path.parent != self._company_directory(company_id):
            raise ValueError("Invalid document path")
        return path

    def delete(self, company_id: int, stored_filename: str) -> None:
        path = self.get_path(company_id, stored_filename)
        path.unlink(missing_ok=True)
