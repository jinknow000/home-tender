from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: str
    name: str
    chunk_count: int


class UploadResponse(BaseModel):
    document_id: str
    document_name: str
    chunk_count: int
    message: str
