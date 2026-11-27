from fastapi.testclient import TestClient

from tests.conftest import register_and_login
from tests.test_documents import PDF, upload


def make_user_company(client: TestClient, email: str):
    token = register_and_login(client, email, email.split("@")[0])
    headers = {"Authorization": f"Bearer {token}"}
    response = client.post(
        "/api/v1/companies",
        json={"name": f"Company {email}"},
        headers=headers,
    )
    assert response.status_code == 201
    return headers, response.json()["id"]


def test_users_cannot_cross_company_access_documents(client: TestClient):
    headers_a, company_a = make_user_company(client, "a@example.com")
    headers_b, company_b = make_user_company(client, "b@example.com")
    doc_a = upload(client, headers_a, company_a, "a.pdf").json()["id"]
    doc_b = upload(client, headers_b, company_b, "b.pdf").json()["id"]

    assert client.get(
        f"/api/v1/companies/{company_a}/documents/{doc_a}", headers=headers_a
    ).status_code == 200
    assert client.get(
        f"/api/v1/companies/{company_b}/documents/{doc_b}", headers=headers_b
    ).status_code == 200

    for path in (
        f"/api/v1/companies/{company_b}/documents/{doc_b}",
        f"/api/v1/companies/{company_b}/documents/{doc_b}/download",
    ):
        assert client.get(path, headers=headers_a).status_code == 403
    assert client.delete(
        f"/api/v1/companies/{company_b}/documents/{doc_b}", headers=headers_a
    ).status_code == 403
    assert client.get(
        f"/api/v1/companies/{company_b}/documents", headers=headers_a
    ).status_code == 403

    # A member cannot switch the company path and use a known document identifier.
    assert client.get(
        f"/api/v1/companies/{company_a}/documents/{doc_b}", headers=headers_a
    ).status_code == 404
