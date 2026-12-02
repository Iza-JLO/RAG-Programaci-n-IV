import uuid
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError
from fastapi import HTTPException

from app.database.postgres.connection import get_postgres_connection


PROCESSED_DIR = Path("/app/storage/processed")
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def process_document(document_id: uuid.UUID):

    with get_postgres_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT filename, file_path
                FROM documents
                WHERE id = %s
                """,
                (document_id,)
            )

            document = cursor.fetchone()

            if document is None:
                raise HTTPException(
                    status_code=404,
                    detail="Documento no encontrado."
                )

            filename, file_path = document

    pdf_path = Path(file_path)

    if not pdf_path.exists():
        raise HTTPException(
            status_code=404,
            detail="No se encontró el archivo PDF."
        )

    markdown_path = PROCESSED_DIR / f"{document_id}.md"

    try:
        with get_postgres_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE documents
                    SET status = 'processing',
                        error_message = NULL,
                        updated_at = NOW()
                    WHERE id = %s
                    """,
                    (document_id,)
                )

        reader = PdfReader(str(pdf_path))

        if reader.is_encrypted:
            raise ValueError(
                "El PDF está protegido con contraseña y no puede procesarse."
            )

        page_count = len(reader.pages)
        extracted_pages = []

        for page_number, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""

            if page_text.strip():
                extracted_pages.append(
                    f"## Página {page_number}\n\n{page_text.strip()}"
                )

        markdown_content = "\n\n".join(extracted_pages)

        if not markdown_content.strip():
            raise ValueError(
                "No se pudo extraer texto del PDF. "
                "Es posible que sea un documento escaneado."
            )

        markdown_path.write_text(
            markdown_content,
            encoding="utf-8"
        )

        with get_postgres_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE documents
                    SET status = 'processed',
                        page_count = %s,
                        processed_path = %s,
                        error_message = NULL,
                        updated_at = NOW()
                    WHERE id = %s
                    """,
                    (
                        page_count,
                        str(markdown_path),
                        document_id
                    )
                )

        return {
            "id": str(document_id),
            "filename": filename,
            "status": "processed",
            "page_count": page_count,
            "processed_path": str(markdown_path),
            "markdown_preview": markdown_content[:1000]
        }

    except Exception as error:
        markdown_path.unlink(missing_ok=True)

        try:
            with get_postgres_connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE documents
                        SET status = 'failed',
                            error_message = %s,
                            updated_at = NOW()
                        WHERE id = %s
                        """,
                        (str(error)[:2000], document_id)
                    )
        except Exception:
            pass

        if isinstance(error, HTTPException):
            raise

        if isinstance(error, ValueError):
            raise HTTPException(
                status_code=422,
                detail=str(error)
            )

        if isinstance(error, PdfReadError):
            raise HTTPException(
                status_code=422,
                detail="El archivo PDF está dañado o no puede leerse."
            )

        raise HTTPException(
            status_code=500,
            detail=f"Error procesando el documento: {str(error)}"
        )