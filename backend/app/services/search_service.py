from fastapi import HTTPException

from qdrant_client.models import (
    Filter,
    FieldCondition,
    MatchValue,
)

from app.database.qdrant.connection import client
from app.services.embedding_service import (
    get_embedding_model,
    COLLECTION_NAME,
    VECTOR_SIZE,
)


def semantic_search(
    query: str,
    limit: int = 5,
    document_id: str | None = None,
):
    if not query.strip():
        raise HTTPException(
            status_code=400,
            detail="La consulta no puede estar vacía."
        )

    if limit < 1 or limit > 20:
        raise HTTPException(
            status_code=400,
            detail="El límite debe estar entre 1 y 20."
        )

    try:
        if not client.collection_exists(COLLECTION_NAME):
            raise HTTPException(
                status_code=404,
                detail="La colección de documentos todavía no existe."
            )

        model = get_embedding_model()

        if model.get_sentence_embedding_dimension() != VECTOR_SIZE:
            raise ValueError(
                "Las dimensiones del modelo no coinciden con VECTOR_SIZE."
            )

        query_vector = model.encode(
            query,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        query_filter = None

        if document_id:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=document_id),
                    )
                ]
            )

        results = client.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector.tolist(),
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
        )

        retrieved_results = []

        for point in results.points:
            payload = point.payload or {}

            if not all(
                key in payload
                for key in (
                    "document_id",
                    "filename",
                    "chunk_id",
                    "text",
                )
            ):
                continue

            retrieved_results.append(
                {
                    "document_id": payload["document_id"],
                    "filename": payload["filename"],
                    "chunk_id": payload["chunk_id"],
                    "text": payload["text"],
                    "score": point.score,
                }
            )

        return {
            "query": query,
            "total_results": len(retrieved_results),
            "results": retrieved_results,
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Error realizando la búsqueda semántica: {str(error)}"
        )