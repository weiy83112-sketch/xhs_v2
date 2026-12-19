"""文章导出接口测试：用假的 LangGraph 图提供状态，不连接真实数据库。"""
import uuid
from types import SimpleNamespace
from urllib.parse import unquote

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1 import workflow as workflow_api
from app.dependencies.auth import get_current_user


USER_ID = uuid.uuid4()


class FakeGraph:
    """只实现导出接口用到的 aget_state。"""

    def __init__(self, snapshot=None, error=None):
        self.snapshot = snapshot
        self.error = error
        self.requested_thread_ids = []

    async def aget_state(self, config):
        self.requested_thread_ids.append(config["configurable"]["thread_id"])
        if self.error is not None:
            raise self.error
        return self.snapshot


@pytest.fixture
def app():
    app = FastAPI()
    app.include_router(workflow_api.router, prefix="/api/v1")

    async def override_current_user():
        return SimpleNamespace(id=USER_ID)

    app.dependency_overrides[get_current_user] = override_current_user
    yield app
    app.dependency_overrides.clear()


@pytest.fixture
def client(app):
    return TestClient(app)


def make_thread_id():
    return f"{USER_ID}_{uuid.uuid4()}"


def install_fake_graph(monkeypatch, graph):
    async def fake_get_graph():
        return graph

    monkeypatch.setattr(workflow_api, "get_graph", fake_get_graph)
    return graph


def test_export_returns_markdown_attachment(monkeypatch, client):
    content = "# 标题 🚀\n\n第一段正文。\n\n- 要点一\n- 要点二\n"
    values = {
        "selected_topic": "AI/技术: 入门?",
        "topic_direction": "AI技术",
        "article_content": content,
    }
    graph = install_fake_graph(
        monkeypatch, FakeGraph(SimpleNamespace(values=dict(values)))
    )
    thread_id = make_thread_id()

    response = client.get(f"/api/v1/workflow/export/{thread_id}")

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/markdown; charset=utf-8"
    assert response.content == content.encode("utf-8")
    disposition = response.headers["content-disposition"]
    assert disposition.startswith("attachment;")
    assert 'filename="article.md"' in disposition
    assert "filename*=UTF-8''" in disposition
    encoded_filename = disposition.split("filename*=UTF-8''", 1)[1]
    assert unquote(encoded_filename) == "AI技术 入门.md"
    assert graph.requested_thread_ids == [thread_id]


def test_export_does_not_modify_state(monkeypatch, client):
    values = {"selected_topic": "选题", "article_content": "# 原文\n"}
    install_fake_graph(monkeypatch, FakeGraph(SimpleNamespace(values=values)))

    response = client.get(f"/api/v1/workflow/export/{make_thread_id()}")

    assert response.status_code == 200
    assert values == {"selected_topic": "选题", "article_content": "# 原文\n"}


def test_export_rejects_empty_article(monkeypatch, client):
    values = {"selected_topic": "选题", "article_content": "  \n\t "}
    install_fake_graph(monkeypatch, FakeGraph(SimpleNamespace(values=values)))

    response = client.get(f"/api/v1/workflow/export/{make_thread_id()}")

    assert response.status_code == 400
    assert response.json()["detail"] == "文章尚未生成，暂不可导出"
    assert "content-disposition" not in response.headers


def test_export_returns_404_when_workflow_not_found(monkeypatch, client):
    install_fake_graph(monkeypatch, FakeGraph(SimpleNamespace(values={})))

    response = client.get(f"/api/v1/workflow/export/{make_thread_id()}")

    assert response.status_code == 404
    assert "未找到工作流" in response.json()["detail"]
    assert "content-disposition" not in response.headers


def test_export_forbids_other_users_thread(monkeypatch, client):
    graph = install_fake_graph(
        monkeypatch, FakeGraph(SimpleNamespace(values={"article_content": "# 别人的文章"}))
    )
    other_users_thread_id = f"{uuid.uuid4()}_{uuid.uuid4()}"

    response = client.get(f"/api/v1/workflow/export/{other_users_thread_id}")

    assert response.status_code == 403
    assert response.json()["detail"] == "无权访问此工作流"
    assert graph.requested_thread_ids == []


def test_export_requires_authentication():
    app = FastAPI()
    app.include_router(workflow_api.router, prefix="/api/v1")
    client = TestClient(app)

    response = client.get(f"/api/v1/workflow/export/{make_thread_id()}")

    # 未携带凭证由现有 HTTPBearer 依赖拒绝（FastAPI 版本不同可能是 401 或 403）
    assert response.status_code in (401, 403)
    assert "content-disposition" not in response.headers


def test_export_returns_500_when_state_read_fails(monkeypatch, client):
    install_fake_graph(monkeypatch, FakeGraph(error=RuntimeError("checkpointer unavailable")))

    response = client.get(f"/api/v1/workflow/export/{make_thread_id()}")

    assert response.status_code == 500
    assert response.json()["detail"] == "导出文章失败: checkpointer unavailable"
