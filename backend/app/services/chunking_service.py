from pathlib import Path
from uuid import UUID

from fastapi import HTTPException

from app.database.postgres.connection import get_postgres_connection


def split_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 100,
):
    if chunk_size <= 0:
        raise ValueError("chunk_size debe ser mayor que cero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap debe ser menor que chunk_size.")

    text = text.strip()

    if not text:
        return []

    chunks = []
    start = 0
    chunk_id = 0

    while start < len(text):
        end = start + chunk_size

        chunk_text = text[start:end].strip()

        if chunk_text:
            chunks.append({
                "chunk_id": chunk_id,
                "text": chunk_text,
            })

            chunk_id += 1

        start += chunk_size - overlap

    return chunks


def get_document_chunks(document_id: UUID):
    with get_postgres_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT filename, processed_path, status
                FROM documents
                WHERE id = %s
                """,
                (document_id,),
            )

            document = cursor.fetchone()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Documento no encontrado.",
        )

    filename, processed_path, status = document

    if status not in ("processed", "embedded"):
        raise HTTPException(
            status_code=400,
            detail="El documento debe estar procesado antes de generar embeddings.",
        )

    if not processed_path:
        raise HTTPException(
            status_code=400,
            detail="El documento no tiene un archivo de texto procesado.",
        )

    processed_file = Path(processed_path)

    if not processed_file.exists():
        raise HTTPException(
            status_code=404,
            detail="No se encontró el archivo de texto procesado.",
        )

    try:
        text = processed_file.read_text(encoding="utf-8")
    except OSError as error:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo leer el texto procesado: {str(error)}",
        )

    chunks = split_text(text)

    return {
        "document_id": str(document_id),
        "filename": filename,
        "total_chunks": len(chunks),
        "chunks": chunks,
    }