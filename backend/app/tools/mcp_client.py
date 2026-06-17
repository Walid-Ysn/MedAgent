"""
MCP Client — connects to the local MCP server for additional clinical tools.
Falls back gracefully if the MCP server is not running.
"""
import httpx
from typing import Optional

from ..config import MCP_SERVER_URL


async def call_mcp_tool(tool_name: str, params: dict) -> dict:
    """
    Calls an MCP tool on the local MCP server.
    Returns the tool result or an error dict.
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{MCP_SERVER_URL}/tools/{tool_name}",
                json=params
            )
            response.raise_for_status()
            return response.json()
    except Exception as e:
        return {"error": str(e), "fallback": True}


async def get_icd10_code(symptom: str) -> str:
    """Fetches a plausible ICD-10 code hint for a given symptom via MCP."""
    result = await call_mcp_tool("get_icd10_hint", {"symptom": symptom})
    if result.get("fallback"):
        return "ICD-10 : Non disponible (serveur MCP non accessible)"
    return result.get("icd10_code", "Non trouvé")


async def get_care_pathway(summary: str) -> str:
    """Gets a care pathway suggestion from the MCP server."""
    result = await call_mcp_tool("suggest_care_pathway", {"summary": summary})
    if result.get("fallback"):
        return "Parcours de soin : Non disponible (serveur MCP non accessible)"
    return result.get("pathway", "Non disponible")
