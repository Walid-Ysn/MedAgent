import os
from unittest.mock import patch, MagicMock

from app.config import MCP_SERVER_URL


def test_mcp_server_url_from_env(monkeypatch):
    monkeypatch.setenv("MCP_SERVER_URL", "http://mcp-server:8001")
    import importlib
    import app.config as config_module

    importlib.reload(config_module)
    assert config_module.MCP_SERVER_URL == "http://mcp-server:8001"


def test_report_agent_uses_configured_mcp_url(monkeypatch):
    monkeypatch.setenv("MCP_SERVER_URL", "http://custom-mcp:9999")
    import importlib
    import app.config as config_module
    import app.nodes.report_agent as report_module

    importlib.reload(config_module)
    importlib.reload(report_module)

    with patch("httpx.Client") as client_cls:
        mock_client = MagicMock()
        client_cls.return_value.__enter__.return_value = mock_client
        mock_response = MagicMock()
        mock_response.json.return_value = {"icd10_code": "J06.9"}
        mock_response.raise_for_status = MagicMock()
        mock_client.post.return_value = mock_response

        report_module.call_mcp_sync("get_icd10_hint", {"symptom": "toux"})
        mock_client.post.assert_called_once()
        url = mock_client.post.call_args[0][0]
        assert url.startswith("http://custom-mcp:9999/tools/get_icd10_hint")
