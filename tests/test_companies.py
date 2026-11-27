from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def test_company_creation_and_admin_member_management(client: TestClient):
    admin_token = register_and_login(client, "admin@example.com", "Admin")
    member_token = register_and_login(client, "member@example.com", "Member")
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    member_headers = {"Authorization": f"Bearer {member_token}"}

    created = client.post(
        "/api/v1/companies", json={"name": "Company A"}, headers=admin_headers
    )
    assert created.status_code == 201
    company_id = created.json()["id"]

    added = client.post(
        f"/api/v1/companies/{company_id}/members",
        json={"email": "member@example.com", "role": "member"},
        headers=admin_headers,
    )
    assert added.status_code == 201
    assert added.json()["role"] == "member"
    assert client.get(
        f"/api/v1/companies/{company_id}/members", headers=member_headers
    ).status_code == 200

    assert client.post(
        f"/api/v1/companies/{company_id}/members",
        json={"email": "member@example.com"},
        headers=member_headers,
    ).status_code == 403
    assert (
        client.get("/api/v1/companies", headers=admin_headers).json()[0]["company"]["name"]
        == "Company A"
    )


def test_company_membership_is_required(client: TestClient):
    token = register_and_login(client, "user@example.com")
    response = client.get(
        "/api/v1/companies/987654", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 403
