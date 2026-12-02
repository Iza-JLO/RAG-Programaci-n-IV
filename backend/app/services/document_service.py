import hashlib
import uuid
from pathlib import Path

from fastapi import UploadFile, HTTPException
from qdrant_client.models import Filter, FieldCondition, MatchValue

from app.database.postgres.connection import get_postgres_connection
from app.database.qdrant.connection import client
from app.services.embedding_service import COLLECTION_NAME


UPLOAD_DIR = Path("/app/storage/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def upload_document(file: UploadFile):
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Solamente se permiten archivos PDF."
        )

    document_id = uuid.uuid4()
    filename = Path(file.filename).name
    file_path = UPLOAD_DIR / f"{document_id}.pdf"

    content = file.file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="El archivo está vacío."
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="El archivo no parece ser un PDF válido."
        )

    file_hash = hashlib.sha256(content).hexdigest()

    try:
        file_path.write_bytes(content)

        with get_postgres_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO documents (
                        id, filename, file_path, file_hash, file_size_bytes
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id, filename, status, created_at
                    """,
                    (
                        document_id,
                        filename,
                        str(file_path),
                        file_hash,
                        len(content),
                    ),
                )

                document = cursor.fetchone()

        return {
            "id": str(document[0]),
            "filename": document[1],
            "status": document[2],
            "created_at": document[3],
        }

    except Exception:
        file_path.unlink(missing_ok=True)
        raise


def list_documents():
    with get_postgres_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, filename, file_size_bytes, status, created_at
                FROM documents
                ORDER BY created_at DESC
                """
            )

            documents = cursor.fetchall()

    return [
        {
            "id": str(row[0]),
            "filename": row[1],
            "file_size_bytes": row[2],
            "status": row[3],
            "created_at": row[4],
        }
        for row in documents
    ]


def delete_document(document_id: uuid.UUID):
    with get_postgres_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT file_path, processed_path
                FROM documents
                WHERE id = %s
                """,
                (document_id,),
            )

            document = cursor.fetchone()

            if document is None:
                raise HTTPException(
                    status_code=404,
                    detail="Documento no encontrado."
                )

    if client.collection_exists(COLLECTION_NAME):
        client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=str(document_id)),
                    )
                ]
            ),
            wait=True,
        )

    with get_postgres_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM documents WHERE id = %s",
                (document_id,),
            )

    file_path, processed_path = document

    Path(file_path).unlink(missing_ok=True)

    if processed_path:
        Path(processed_path).unlink(missing_ok=True)

    return {
        "message": "Documento y sus datos asociados eliminados correctamente.",
        "document_id": str(document_id),
    }