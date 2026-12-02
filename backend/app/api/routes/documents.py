from uuid import UUID

from fastapi import APIRouter, File, UploadFile

from app.services.document_service import (
    upload_document,
    list_documents,
    delete_document,
)

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload")
def upload_pdf(file: UploadFile = File(...)):
    return upload_document(file)


@router.get("/")
def get_documents():
    return list_documents()


@router.delete("/{document_id}")
def remove_document(document_id: UUID):
    return delete_document(document_id)