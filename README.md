# Multi-Tenant Document Management API

A synchronous SQLAlchemy/FastAPI backend for multiple companies sharing one SQLite database and one application. Users authenticate with JWT bearer tokens, and company membership is checked on every company-scoped route. Uploaded documents are PDFs stored on the local filesystem in a company-specific directory.

## Architecture

- `app/routers`: HTTP endpoints and request/response wiring.
- `app/services`: authentication, company, and document business logic.
- `app/models`: SQLAlchemy 2.0 relational models.
- `app/schemas`: Pydantic v2 API schemas.
- `app/dependencies`: authenticated-user, tenant-membership, and administrator checks.
- `app/storage`: filesystem operations separated from the HTTP layer.
- `alembic/versions`: schema migration history.

The database contains four tables: `users`, `companies`, `company_users`, and `documents`. A user can belong to multiple companies through `company_users`, whose `(user_id, company_id)` pair is unique. A company creator receives the `admin` role. Administrators may add existing registered users as company members. Documents reference both their company and uploader.

## Tenant isolation and authorization

The caller supplies a company identifier in the URL, but it never determines access by itself. A reusable dependency looks up a `company_users` membership for the authenticated user and requested company. Non-members receive `403`. Every document query filters by both document UUID and the authorized company ID, so a document belonging to another company is indistinguishable from a missing one (`404`). Company administration endpoints additionally require the `admin` role.

## Authentication

Registration stores an Argon2 password hash and rejects duplicate email addresses. Login returns a signed HS256 JWT with an expiry. Protected routes use the bearer token to resolve an active user. Set a high-entropy `SECRET_KEY` outside source control; tokens are invalid if missing, malformed, or expired.

## API

All endpoints are under `/api/v1`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/register` | Register a user (`name`, `email`, `password`; password minimum 12 characters) |
| POST | `/auth/login` | Exchange JSON email/password for an access token |
| GET | `/auth/me` | Get the authenticated user |
| POST | `/companies` | Create a company; creator becomes admin |
| GET | `/companies` | List the caller's companies and roles |
| GET | `/companies/{company_id}` | Get a company (member required) |
| POST | `/companies/{company_id}/members` | Add a registered user by email (admin required; optional `role`) |
| GET | `/companies/{company_id}/members` | List members (member required) |
| POST | `/companies/{company_id}/documents/upload` | Upload one PDF as multipart field `file` |
| GET | `/companies/{company_id}/documents?limit=20&offset=0` | List tenant documents with pagination |
| GET | `/companies/{company_id}/documents/{document_id}` | Get document metadata |
| GET | `/companies/{company_id}/documents/{document_id}/download` | Download the PDF |
| DELETE | `/companies/{company_id}/documents/{document_id}` | Delete metadata and stored file |

Documents are limited to 10 MiB. Upload validates the `.pdf` extension, `application/pdf` MIME type, and `%PDF-` signature. Original names are retained as metadata, but generated UUID filenames are used for storage. Files are stored under `uploads/company_<id>/`.

## Setup

Requires Python 3.12+. SQLite is included with Python, so no database server is needed. From the project root, create and activate a virtual environment, then install:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The default database is `multi_tenant.db` in the project root. Copy `.env.example` to `.env` if you want to configure the environment, and set a unique random `SECRET_KEY`. The application reads environment variables directly; export them in the shell or load them with your preferred local environment manager. Do not commit `.env`. The pre-existing `documents.db` belongs to the old prototype and is not modified.

Run the schema migration:

```powershell
alembic upgrade head
```

Start the API:

```powershell
uvicorn app.main:app --reload
```

Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

## Sample requests

Register and log in:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/v1/auth/register `
  -H "Content-Type: application/json" `
  -d "{\"name\":\"Ada\",\"email\":\"ada@example.com\",\"password\":\"a-long-password-123\"}"

curl.exe -X POST http://127.0.0.1:8000/api/v1/auth/login `
  -H "Content-Type: application/json" `
  -d "{\"email\":\"ada@example.com\",\"password\":\"a-long-password-123\"}"
```

Use the returned `access_token` as a bearer token:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/v1/companies `
  -H "Authorization: Bearer <access_token>" `
  -H "Content-Type: application/json" `
  -d "{\"name\":\"Company A\"}"

curl.exe -X POST http://127.0.0.1:8000/api/v1/companies/1/documents/upload `
  -H "Authorization: Bearer <access_token>" `
  -F "file=@report.pdf;type=application/pdf"
```

## Migrations and tests

```powershell
alembic revision --autogenerate -m "describe schema change"
alembic upgrade head
pytest
```

Tests use an isolated in-memory SQLite database and temporary upload directory. Schema creation is migration-driven rather than performed at application startup.

## Security considerations

- Never accept tenant identity from an unverified header; membership derives authorization from the authenticated user and URL company ID.
- Keep `SECRET_KEY` secret and rotate it deliberately; changing it invalidates issued tokens.
- Use HTTPS in deployment and set an appropriately short token lifetime.
- The upload size limit is enforced while reading, and stored paths are generated by the server, not from user filenames.
- Local filesystem storage is suitable for a single application host. Back up `multi_tenant.db` and the corresponding uploads directory together.
- This assessment implementation deliberately has no public user self-join or company deletion endpoint. Company admins add already-registered users.
