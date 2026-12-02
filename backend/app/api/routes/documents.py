from uuid import UUID
from app.services.search_service import semantic_search
from fastapi import APIRouter, File, UploadFile
from app.services.embedding_service import embed_document
from app.services.document_service import (
    upload_document,
    list_documents,
    delete_document,
)

from app.services.pdf_extraction_service import process_document

from app.services.chunking_service import get_document_chunks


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


@router.post("/{document_id}/process")
def process_pdf(document_id: UUID):
    return process_document(document_id)


@router.get("/{document_id}/chunks")
def get_chunks(document_id: UUID):
    return get_document_chunks(document_id)

@router.post("/{document_id}/embed")
def generate_embeddings(document_id: UUID):
    return embed_document(document_id)

@router.get("/search")
def search_documents(
    query: str,
    limit: int = 5,
    document_id: UUID | None = None,
):
    return semantic_search(
        query=query,
        limit=limit,
        document_id=str(document_id) if document_id else None,
    )