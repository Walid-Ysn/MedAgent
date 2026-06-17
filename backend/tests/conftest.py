import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

os.environ.setdefault("OPENAI_API_KEY", "test-key-for-unit-tests")
os.environ.setdefault("MCP_SERVER_URL", "http://localhost:8001")


@pytest.fixture
def mock_llm():
    """Avoid real OpenAI calls in diagnostic and report agents."""
    diagnostic_response = MagicMock(
        content=(
            "Synthèse clinique préliminaire.\n"
            "Niveau d'urgence estimé : faible.\n"
            "Orientation clinique préliminaire uniquement."
        )
    )
    report_response = MagicMock(
        content=(
            "Rapport final d'orientation clinique préliminaire.\n"
            "⚠️ Ce système ne remplace pas une consultation médicale."
        )
    )

    with (
        patch("app.nodes.diagnostic_agent.llm") as diag_llm,
        patch("app.nodes.report_agent.llm") as report_llm,
        patch("app.nodes.report_agent.call_mcp_sync", return_value={"fallback": True}),
    ):
        diag_llm.invoke.return_value = diagnostic_response
        report_llm.invoke.return_value = report_response
        yield
