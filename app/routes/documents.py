from typing import List
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.schemas import DocumentItem, DocumentUploadResponse
from app.services.document_service import DocumentService

router = APIRouter(prefix="/api/documents", tags=["documents"])

@router.get("", response_model=List[DocumentItem])
async def list_documents():
    docs = DocumentService.list_documents()
    return [
        DocumentItem(
            id=d["id"],
            filename=d["filename"],
            file_type=d["file_type"],
            size_bytes=d["size_bytes"],
            chunk_count=d["chunk_count"],
            created_at=d["created_at"]
        )
        for d in docs
    ]

@router.post("", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Invalid uploaded filename.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        result = DocumentService.process_and_store_document(
            filename=file.filename,
            content_bytes=content
        )
        return DocumentUploadResponse(**result)
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(exc)}")

@router.delete("/{document_id}")
async def delete_document(document_id: str):
    deleted = DocumentService.delete_document(document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"status": "deleted", "id": document_id}
