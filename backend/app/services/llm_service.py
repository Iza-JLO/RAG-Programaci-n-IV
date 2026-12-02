from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException

from app.core.config import settings
from app.database.postgres.connection import get_postgres_connection


def get_fernet():
    if not settings.ENCRYPTION_KEY:
        raise HTTPException(
            status_code=500,
            detail="La clave de cifrado ENCRYPTION_KEY no está configurada."
        )

    try:
        return Fernet(settings.ENCRYPTION_KEY.encode())

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="La clave ENCRYPTION_KEY no tiene un formato válido."
        )


def encrypt_api_key(api_key: str | None):
    if not api_key:
        return None

    fernet = get_fernet()

    return fernet.encrypt(api_key.encode()).decode()


def decrypt_api_key(encrypted_api_key: str | None):
    if not encrypted_api_key:
        return None

    fernet = get_fernet()

    try:
        return fernet.decrypt(
            encrypted_api_key.encode()
        ).decode()

    except InvalidToken:
        raise HTTPException(
            status_code=500,
            detail="No se pudo descifrar la API Key. Verifica ENCRYPTION_KEY."
        )


def save_llm_config(
    provider: str,
    base_url: str | None,
    model: str,
    api_key: str | None,
):
    if not provider.strip() or not model.strip():
        raise HTTPException(
            status_code=400,
            detail="El proveedor y el modelo son obligatorios."
        )

    api_key = api_key.strip() if api_key else None

    encrypted_api_key = encrypt_api_key(api_key)

    with get_postgres_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE llm_configs SET is_active = FALSE"
            )

            cursor.execute(
                """
                INSERT INTO llm_configs (
                    provider,
                    base_url,
                    model,
                    api_key_encrypted,
                    is_active
                )
                VALUES (%s, %s, %s, %s, TRUE)
                RETURNING id, provider, base_url, model, is_active, created_at
                """,
                (
                    provider,
                    base_url,
                    model,
                    encrypted_api_key,
                ),
            )

            config = cursor.fetchone()

    return {
        "id": str(config[0]),
        "provider": config[1],
        "base_url": config[2],
        "model": config[3],
        "is_active": config[4],
        "created_at": config[5],
    }


def get_active_llm_config():
    with get_postgres_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, provider, base_url, model, api_key_encrypted
                FROM llm_configs
                WHERE is_active = TRUE
                ORDER BY updated_at DESC
                LIMIT 1
                """
            )

            config = cursor.fetchone()

    if config is None:
        raise HTTPException(
            status_code=404,
            detail="No hay ningún proveedor LLM configurado."
        )

    return {
        "id": str(config[0]),
        "provider": config[1],
        "base_url": config[2],
        "model": config[3],
        "api_key": decrypt_api_key(config[4]),
    }


def list_llm_configs():
    with get_postgres_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, provider, base_url, model, is_active, created_at
                FROM llm_configs
                ORDER BY created_at DESC
                """
            )

            configs = cursor.fetchall()

    return [
        {
            "id": str(row[0]),
            "provider": row[1],
            "base_url": row[2],
            "model": row[3],
            "is_active": row[4],
            "created_at": row[5],
        }
        for row in configs
    ]