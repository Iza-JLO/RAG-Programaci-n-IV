import uuid

from fastapi import HTTPException
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FilterSelector,
    FieldCondition,
    MatchValue,
    HasIdCondition,
)

from app.database.qdrant.connection import client
from app.database.postgres.connection import get_postgres_connection
from app.services.chunking_service import get_document_chunks


COLLECTION_NAME = "documents"
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
VECTOR_SIZE = 384

_model = None


def get_embedding_model():
    global _model

    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(MODEL_NAME, device="cpu")

    return _model


def create_collection():
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE,
            ),
        )


def embed_document(document_id: uuid.UUID):
    document_data = get_document_chunks(document_id)

    chunks = document_data["chunks"]

    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="El documento no contiene fragmentos para generar embeddings.",
        )

    try:
        model = get_embedding_model()

        texts = [chunk["text"] for chunk in chunks]

        embeddings = model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        if embeddings.shape[1] != VECTOR_SIZE:
            raise ValueError(
                f"Dimensión incorrecta: se esperaban {VECTOR_SIZE}, "
                f"pero se obtuvieron {embeddings.shape[1]}."
            )

        create_collection()

        points = []

        for chunk, embedding in zip(chunks, embeddings):
            point_id = str(
                uuid.uuid5(
                    uuid.NAMESPACE_URL,
                    f"{document_id}_{chunk['chunk_id']}",
                )
            )

            points.append(
                PointStruct(
                    id=point_id,
                    vector=embedding.tolist(),
                    payload={
                        "document_id": str(document_id),
                        "filename": document_data["filename"],
                        "chunk_id": chunk["chunk_id"],
                        "text": chunk["text"],
                    },
                )
            )

        client.upsert(
            collection_name=COLLECTION_NAME,
            points=points,
            wait=True,
        )

        client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=FilterSelector(
                filter=Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=str(document_id)),
                        )
                    ],
                    must_not=[
                        HasIdCondition(
                            has_id=[point.id for point in points]
                        )
                    ],
                )
            ),
            wait=True,
        )

        with get_postgres_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE documents
                    SET status = 'embedded',
                        updated_at = NOW(),
                        error_message = NULL
                    WHERE id = %s
                    """,
                    (document_id,),
                )

        return {
            "document_id": str(document_id),
            "filename": document_data["filename"],
            "total_chunks": len(points),
            "collection": COLLECTION_NAME,
            "embedding_model": MODEL_NAME,
            "vector_dimensions": VECTOR_SIZE,
            "status": "embedded",
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Error al generar los embeddings: {str(error)}",
        )