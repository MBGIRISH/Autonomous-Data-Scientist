"""Tests for project CRUD endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_project(client: AsyncClient, auth_headers: dict) -> None:
    response = await client.post("/api/v1/projects", json={"name": "Test Project", "description": "A test"}, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Project"
    assert "id" in data


@pytest.mark.asyncio
async def test_list_projects(client: AsyncClient, auth_headers: dict) -> None:
    await client.post("/api/v1/projects", json={"name": "Proj A"}, headers=auth_headers)
    await client.post("/api/v1/projects", json={"name": "Proj B"}, headers=auth_headers)
    response = await client.get("/api/v1/projects", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert data["total"] >= 2


@pytest.mark.asyncio
async def test_get_project_not_found(client: AsyncClient, auth_headers: dict) -> None:
    import uuid
    response = await client.get(f"/api/v1/projects/{uuid.uuid4()}", headers=auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_project(client: AsyncClient, auth_headers: dict) -> None:
    create_resp = await client.post("/api/v1/projects", json={"name": "Original Name"}, headers=auth_headers)
    project_id = create_resp.json()["id"]
    response = await client.patch(f"/api/v1/projects/{project_id}", json={"name": "Updated Name"}, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Name"


@pytest.mark.asyncio
async def test_delete_project(client: AsyncClient, auth_headers: dict) -> None:
    create_resp = await client.post("/api/v1/projects", json={"name": "To Delete"}, headers=auth_headers)
    project_id = create_resp.json()["id"]
    del_resp = await client.delete(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert del_resp.status_code == 204
    get_resp = await client.get(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert get_resp.status_code == 404
