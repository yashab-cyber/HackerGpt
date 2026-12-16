"""End-to-end backend tests covering chat, routing, RAG memory, knowledge graph, screen consent, automation, projects, and wipe."""

import pytest


@pytest.mark.asyncio
async def test_health_and_model_registry(api_client):
    health = await api_client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    models = await api_client.get("/api/v1/models")
    assert models.status_code == 200
    items = models.json()
    assert len(items) >= 6
    assert any(m["id"] == "nova-core-offline" and m["is_downloaded"] for m in items)

    switched = await api_client.post("/api/v1/models/switch", json={"model_id": "gemini-2.0-flash"})
    assert switched.status_code == 200
    assert switched.json()["is_active"] is True


@pytest.mark.asyncio
async def test_memory_crud_semantic_search_knowledge_graph_and_rag_chat(api_client):
    mem_resp = await api_client.post(
        "/api/v1/memories",
        json={
            "layer": "long_term",
            "category": "project",
            "title": "Project Atlas",
            "content": "Meeting with Maya Chen about Project Atlas Kubernetes deployment on Friday at 3 PM.",
            "importance": 0.9,
            "pinned": True,
            "tags": ["atlas", "kubernetes", "maya"],
        },
    )
    assert mem_resp.status_code == 201
    mem_id = mem_resp.json()["id"]

    search_resp = await api_client.post(
        "/api/v1/memories/search",
        json={"query": "When is the Kubernetes meeting for Atlas?", "limit": 5},
    )
    assert search_resp.status_code == 200
    hits = search_resp.json()
    assert len(hits) >= 1
    assert hits[0]["memory"]["id"] == mem_id
    assert len(hits[0]["graph_neighbors"]) >= 1

    graph_resp = await api_client.get("/api/v1/memories/graph")
    assert graph_resp.status_code == 200
    graph = graph_resp.json()
    assert len(graph["nodes"]) >= 2
    assert len(graph["edges"]) >= 1

    chat_resp = await api_client.post(
        "/api/v1/chat",
        json={
            "message": "What do you remember about Project Atlas and remind me to open https://example.com",
            "offline_mode": True,
            "use_memory_rag": True,
        },
    )
    assert chat_resp.status_code == 200
    chat = chat_resp.json()
    assert chat["route_target"] == "local"
    assert chat["model_used"] == "nova-core-offline"
    assert "Project Atlas" in chat["reply"]
    assert len(chat["retrieved_memories"]) >= 1
    assert any(a["action_type"] == "launch_website" for a in chat["proposed_actions"])

    # Update & Export
    patch_resp = await api_client.patch(f"/api/v1/memories/{mem_id}", json={"importance": 0.95})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["importance"] == 0.95

    md_export = await api_client.get("/api/v1/memories/export?format=markdown")
    assert md_export.status_code == 200
    assert "Project Atlas" in md_export.text

    del_resp = await api_client.delete(f"/api/v1/memories/{mem_id}")
    assert del_resp.status_code == 200


@pytest.mark.asyncio
async def test_screen_consent_gate_and_automation_confirmation_gate(api_client):
    denied = await api_client.post(
        "/api/v1/screen/analyze",
        json={
            "consent_granted": False,
            "app_package": "com.android.chrome",
            "app_label": "Chrome",
            "extracted_text": "Private bank statement",
        },
    )
    assert denied.status_code == 403

    allowed = await api_client.post(
        "/api/v1/screen/analyze",
        json={
            "consent_granted": True,
            "app_package": "com.android.chrome",
            "app_label": "Chrome",
            "extracted_text": "Invoice due Dec 15 for $450.00. Contact billing@acme.io or https://acme.io/pay",
            "save_to_memory": True,
        },
    )
    assert allowed.status_code == 200
    data = allowed.json()
    assert data["screen_type"] == "webpage"
    assert data["saved_memory_id"] is not None
    assert any("billing@acme.io" in item for item in data["important_items"])

    # Sensitive automation without confirmation must return 403
    blocked_auto = await api_client.post(
        "/api/v1/automation/execute",
        json={"action_type": "draft_message", "target": "sms", "params": {"body": "Hi"}, "confirmed_by_user": False},
    )
    assert blocked_auto.status_code == 403

    # Confirmed automation succeeds and logs audit record
    ok_auto = await api_client.post(
        "/api/v1/automation/execute",
        json={"action_type": "draft_message", "target": "sms", "params": {"body": "Hi"}, "confirmed_by_user": True},
    )
    assert ok_auto.status_code == 200
    assert ok_auto.json()["status"] == "authorized"

    history = await api_client.get("/api/v1/automation/history")
    assert history.status_code == 200
    assert len(history.json()) >= 2


@pytest.mark.asyncio
async def test_projects_dashboard_and_privacy_wipe(api_client):
    proj = await api_client.post(
        "/api/v1/projects",
        json={"name": "NovaDroid Launch", "description": "Release prep", "priority": "high"},
    )
    assert proj.status_code == 201
    pid = proj.json()["id"]

    task = await api_client.post(
        f"/api/v1/projects/{pid}/tasks",
        json={"title": "Verify unit tests", "priority": "high", "reminder_enabled": True},
    )
    assert task.status_code == 201
    tid = task.json()["id"]

    toggled = await api_client.patch(f"/api/v1/projects/tasks/{tid}", json={"completed": True})
    assert toggled.status_code == 200
    assert toggled.json()["completed"] is True

    dash = await api_client.get("/api/v1/system/dashboard")
    assert dash.status_code == 200
    assert dash.json()["counts"]["projects"] >= 1

    bad_wipe = await api_client.post("/api/v1/system/wipe", json={"confirm_phrase": "WRONG"})
    assert bad_wipe.status_code == 400

    wipe = await api_client.post(
        "/api/v1/system/wipe",
        json={"confirm_phrase": "DELETE_ALL_NOVADROID_DATA"},
    )
    assert wipe.status_code == 200
    assert wipe.json()["wiped"] is True

    dash_after = await api_client.get("/api/v1/system/dashboard")
    assert dash_after.json()["counts"]["projects"] == 0
