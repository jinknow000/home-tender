import os
import asyncio
import tempfile
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.core.rag import process_document, list_documents, delete_document, SUPPORTED_EXTENSIONS
from app.schemas.knowledge import DocumentResponse, UploadResponse
from app.config import MAX_UPLOAD_SIZE_MB

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(400, f"不支持的文件类型: {ext}，支持: {', '.join(SUPPORTED_EXTENSIONS)}")

    # Fix filename encoding: try to recover from mojibake
    filename = file.filename or "unknown"
    if filename and filename != "unknown":
        # If it looks like valid UTF-8, keep as-is (browser upload)
        try:
            filename.encode('ascii')
        except UnicodeEncodeError:
            # Non-ASCII filename — already UTF-8 from browser, keep it
            pass
        # Check if it might be garbled (GBK bytes interpreted as latin-1)
        if any(ord(c) > 127 and ord(c) < 256 for c in filename):
            for enc in ['gbk', 'gb2312', 'gb18030']:
                try:
                    decoded = filename.encode('latin-1').decode(enc)
                    if any('一' <= c <= '鿿' for c in decoded):
                        filename = decoded
                        break
                except (UnicodeDecodeError, UnicodeEncodeError):
                    continue

    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(400, f"文件大小超过 {MAX_UPLOAD_SIZE_MB}MB 限制")

    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = await asyncio.to_thread(process_document, tmp_path, filename)
        return UploadResponse(
            document_id=result["document_id"],
            document_name=result["document_name"],
            chunk_count=result["chunk_count"],
            message=f"上传成功，已处理 {result['chunk_count']} 个文本块",
        )
    except Exception as e:
        raise HTTPException(500, f"文档处理失败: {str(e)}")
    finally:
        os.unlink(tmp_path)


@router.get("/documents", response_model=list[DocumentResponse])
async def get_documents():
    docs = await asyncio.to_thread(list_documents)
    return [
        DocumentResponse(
            id=d["id"],
            name=d["name"],
            chunk_count=d["chunk_count"],
        )
        for d in docs
    ]


@router.delete("/documents/{document_id}")
async def remove_document(document_id: str):
    try:
        await asyncio.to_thread(delete_document, document_id)
        return {"message": "文档已删除"}
    except Exception as e:
        raise HTTPException(500, f"删除失败: {str(e)}")
