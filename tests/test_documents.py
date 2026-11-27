from io import BytesIO

from fastapi.testclient import TestClient

from tests.conftest import register_and_login


PDF = b"%PDF-1.7\nexample pdf content"


def make_company_client(client: TestClient, email: str = "owner@example.com"):
    token = register_and_login(client, email)
    headers = {"Authorization": f"Bearer {token}"}
    company = client.post(
        "/api/v1/companies", json={"name": f"Company for {email}"}, headers=headers
    ).json()
    return headers, company["id"]


def upload(client: TestClient, headers: dict[str, str], company_id: int, filename="report.pdf", content=PDF, content_type="application/pdf"):
    return client.post(
        f"/api/v1/companies/{company_id}/documents/upload",
        headers=headers,
        files={"file": (filename, BytesIO(content), content_type)},
    )


def test_upload_list_details_download_delete(client: TestClient):
    headers, company_id = make_company_client(client)
    uploaded = upload(client, headers, company_id)
    assert uploaded.status_code == 201, uploaded.text
    document = uploaded.json()
    document_id = document["id"]
    assert document["original_filename"] == "report.pdf"
    assert document["file_size"] == len(PDF)

    listing = client.get(
        f"/api/v1/companies/{company_id}/documents?limit=1&offset=0",
        headers=headers,
    )
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["id"] == document_id
    assert client.get(
        f"/api/v1/companies/{company_id}/documents/{document_id}", headers=headers
    ).status_code == 200

    download = client.get(
        f"/api/v1/companies/{company_id}/documents/{document_id}/download",
        headers=headers,
    )
    assert download.status_code == 200
    assert download.content == PDF
    assert client.delete(
        f"/api/v1/companies/{company_id}/documents/{document_id}", headers=headers
    ).status_code == 204
    assert client.get(
        f"/api/v1/companies/{company_id}/documents/{document_id}", headers=headers
    ).status_code == 404


def test_upload_rejects_bad_extension_mime_signature_and_oversize(client: TestClient):
    headers, company_id = make_company_client(client)
    assert upload(client, headers, company_id, "report.txt").status_code == 400
    assert upload(
        client, headers, company_id, "report.pdf", content_type="text/plain"
    ).status_code == 400
    assert upload(client, headers, company_id, "report.pdf", b"not a PDF").status_code == 400
    assert upload(
        client, headers, company_id, "large.pdf", b"%PDF-" + b"x" * (10 * 1024 * 1024)
    ).status_code == 413


def test_listing_pagination_and_missing_document(client: TestClient):
    headers, company_id = make_company_client(client)
    upload(client, headers, company_id, "first.pdf")
    upload(client, headers, company_id, "second.pdf")
    page = client.get(
        f"/api/v1/companies/{company_id}/documents?limit=1&offset=1",
        headers=headers,
    )
    assert page.status_code == 200
    assert page.json()["total"] == 2
    assert len(page.json()["items"]) == 1
    assert client.get(
        f"/api/v1/companies/{company_id}/documents/00000000-0000-0000-0000-000000000001",
        headers=headers,
    ).status_code == 404
