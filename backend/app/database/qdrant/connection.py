from qdrant_client import QdrantClient

from app.core.config import settings


client = QdrantClient(
    url=settings.QDRANT_URL,
    timeout=5
)


def check_qdrant_connection():

    collections = client.get_collections()

    return collections is not None