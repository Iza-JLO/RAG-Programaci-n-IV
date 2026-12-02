# RAG-Programaci-n-IV

# RAG Para uso Personal Estudiantil

Plataforma de generación aumentada por recuperación (Retrieval-Augmented Generation, RAG) para consultar documentos PDF mediante modelos de lenguaje.

El proyecto utiliza una arquitectura cliente-servidor basada en FastAPI, PostgreSQL y Qdrant. El procesamiento documental se realizará mediante Docling y la generación de respuestas utilizará modelos accesibles a través de una API compatible con OpenAI.

## 1. Arquitectura tecnológica

| Componente | Tecnología | Responsabilidad |
|---|---|---|
| Backend | Python + FastAPI | API y lógica de negocio |
| Base de datos relacional | PostgreSQL 17 | Documentos, conversaciones y mensajes |
| Base de datos vectorial | Qdrant | Almacenamiento y recuperación de embeddings |
| Procesamiento documental | Docling | Extracción y estructuración de documentos PDF |
| Embeddings | Sentence Transformers | Representación vectorial del contenido |
| LLM | API compatible con OpenAI | Generación de respuestas |
| Contenedores | Docker Compose | Orquestación de servicios |
| Frontend (pendiente) | React + Vite | Interfaz de usuario |

## 2. Estructura del proyecto

```text
RAG-Programaci-n-IV/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   │       └── documents.py
│   │   │
│   │   ├── core/
│   │   │   └── config.py
│   │   │
│   │   ├── database/
│   │   │   ├── postgres/
│   │   │   │   ├── connection.py
│   │   │   │   └── schema.sql
│   │   │   │
│   │   │   └── qdrant/
│   │   │       └── connection.py
│   │   │
│   │   ├── services/
│   │   │   └── document_service.py
│   │   │
│   │   └── main.py
│   │
│   ├── Dockerfile
│   └── requirements.txt
│
├── infrastructure/
│
├── storage/
│   ├── uploads/
│   └── processed/
│
├── .env
├── .gitignore
├── docker-compose.yml
└── README.md
```

## 3. Requisitos

- Ubuntu o una distribución Linux compatible.
- Docker Engine.
- Docker Compose.
- Git (opcional).

## 4. Configuración inicial

Clonar o descargar el proyecto y acceder a su directorio:

```bash
cd ~/Documentos/RAG-Programaci-n-IV
```

Configurar las variables de entorno en `.env`.

Ejemplo de configuración de desarrollo:

```env
POSTGRES_USER=rag_user
POSTGRES_PASSWORD=rag_password
POSTGRES_DB=rag_database
POSTGRES_PORT=5432

QDRANT_PORT=6333
QDRANT_GRPC_PORT=6334

BACKEND_PORT=8000

POSTGRES_HOST=postgres
QDRANT_URL=http://qdrant:6333
```

**Importante:** las credenciales anteriores son valores de desarrollo. Deben sustituirse por credenciales seguras en otros entornos. El archivo `.env` no debe publicarse en Git.

## 5. Ejecución del proyecto

### Iniciar los servicios

Desde la raíz del proyecto:

```bash
sudo docker compose up -d
```

### Reconstruir los servicios

Cuando se modifiquen las dependencias o la configuración del backend:

```bash
sudo docker compose up -d --build
```

### Comprobar el estado

```bash
sudo docker compose ps
```

### Ver los registros

```bash
sudo docker compose logs -f
```

### Comprobar la disponibilidad de la API

```bash
curl http://localhost:8000/health/ready
```

Respuesta esperada:

```json
{
  "status": "ready",
  "services": {
    "postgres": true,
    "qdrant": true
  }
}
```

## 6. Servicios disponibles

| Servicio | Dirección |
|---|---|
| FastAPI | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| Qdrant Dashboard | http://localhost:6333/dashboard |
| PostgreSQL | localhost:5432 |

## 7. Base de datos PostgreSQL

La aplicación utiliza PostgreSQL para almacenar información estructurada.

Actualmente existen cuatro tablas:

| Tabla | Descripción |
|---|---|
| `documents` | Metadatos y estado de los documentos |
| `conversations` | Conversaciones registradas |
| `messages` | Mensajes asociados a cada conversación |
| `llm_configs` | Configuración de proveedores y modelos LLM |

### Acceder a PostgreSQL

```bash
sudo docker exec -it rag_postgres psql -U rag_user -d rag_database
```

Consultar las tablas:

```sql
\dt
```

Salir:

```sql
\q
```

El esquema inicial se encuentra en:

```text
backend/app/database/postgres/schema.sql
```

## 8. Base de datos vectorial

Qdrant se utilizará para almacenar los embeddings generados a partir de los fragmentos de documentos.

Cada vector podrá asociarse con información adicional, como:

- Identificador del documento.
- Número de página.
- Contenido del fragmento.
- Metadatos del documento.

La recuperación vectorial permitirá encontrar los fragmentos relevantes para responder las consultas del usuario.

## 9. API de documentos

Actualmente están implementados los siguientes endpoints:

| Método | Endpoint | Descripción |
|---|---|---|
| POST | `/documents/upload` | Subir un documento PDF |
| GET | `/documents/` | Consultar documentos registrados |
| DELETE | `/documents/{document_id}` | Eliminar un documento |

Las operaciones pueden probarse desde Swagger UI:

http://localhost:8000/docs

Los documentos se almacenan físicamente en:

```text
storage/uploads/
```

Los archivos procesados se almacenarán en:

```text
storage/processed/
```

## 10. Persistencia de datos

Docker Compose utiliza volúmenes persistentes para PostgreSQL y Qdrant.

Los documentos PDF se conservan mediante volúmenes vinculados a los directorios locales:

```text
storage/uploads/
storage/processed/
```

Por tanto, detener o recrear los contenedores no implica eliminar automáticamente los datos persistentes.

**No utilizar `docker compose down -v` salvo que se desee eliminar también los volúmenes.**

## 11. Estado actual del desarrollo

### Implementado

- [x] Infraestructura Docker Compose.
- [x] Contenedor PostgreSQL.
- [x] Contenedor Qdrant.
- [x] Backend FastAPI.
- [x] Conexión entre FastAPI y PostgreSQL.
- [x] Conexión entre FastAPI y Qdrant.
- [x] Endpoint de comprobación de disponibilidad.
- [x] Esquema inicial de PostgreSQL.
- [x] Almacenamiento persistente de documentos.
- [x] Endpoint para subir PDFs.
- [x] Endpoint para consultar documentos.
- [x] Endpoint para eliminar documentos.

### Pendiente

- [ ] Integración de Docling.
- [ ] Extracción y estructuración del contenido PDF.
- [ ] Estrategia de fragmentación (chunking).
- [ ] Generación de embeddings con Sentence Transformers.
- [ ] Creación y configuración de colecciones en Qdrant.
- [ ] Indexación de fragmentos.
- [ ] Recuperación de información relevante.
- [ ] Integración con modelos de lenguaje mediante API compatible con OpenAI.
- [ ] Implementación del sistema de chat RAG.
- [ ] Gestión de conversaciones y mensajes desde la API.
- [ ] Interfaz gráfica con React y Vite.
- [ ] Visualización de documentos y colecciones vectoriales.
- [ ] Pruebas y evaluación del sistema.

## 12. Objetivo final

Construir una plataforma RAG que permita cargar documentos PDF, procesarlos, indexar su contenido en una base de datos vectorial y realizar consultas en lenguaje natural mediante modelos de lenguaje.

La aplicación permitirá configurar el proveedor LLM, consultar documentos mediante recuperación semántica y visualizar información sobre los documentos y su almacenamiento vectorial.