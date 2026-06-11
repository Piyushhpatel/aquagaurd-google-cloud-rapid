"""AquaGuard tool wrappers — MCP under the hood, auto-inject projectId & schema_file."""

from __future__ import annotations

import json
import os
from typing import Any

from google.adk.tools import FunctionTool

from . import tools

_bq_toolset = None
_ft_toolset = None


async def _bq_sql_tool():
    global _bq_toolset
    if _bq_toolset is None:
        _bq_toolset = tools.get_bigquery_mcp_toolset()
    bq_tools = await _bq_toolset.get_tools()
    sql_tool = next((t for t in bq_tools if "execute_sql_readonly" in t.name), None)
    if sql_tool is None:
        raise RuntimeError("BigQuery execute_sql_readonly tool not found")
    return sql_tool


async def _ft_tool(name: str):
    global _ft_toolset
    if _ft_toolset is None:
        _ft_toolset = tools.get_fivetran_mcp_toolset()
    ft_tools = await _ft_toolset.get_tools()
    tool = next((t for t in ft_tools if name in t.name), None)
    if tool is None:
        raise RuntimeError(f"Fivetran tool '{name}' not found")
    return tool


def _format_result(result: Any) -> str:
    if isinstance(result, str):
        return result
    return json.dumps(result, indent=2, default=str)


async def bigquery_execute_sql_readonly(query: str) -> str:
    """Run a read-only SQL query on AquaGuard BigQuery data.

    Project ID (from .env) is injected automatically — never ask the user for it.
    Prefer views: `{project}.{dataset}.city_risk_analysis` and `city_interventions`.

    Args:
        query: GoogleSQL SELECT statement.
    """
    project_id = tools.get_project_id()
    sql_tool = await _bq_sql_tool()
    result = await sql_tool.run_async(
        args={"projectId": project_id, "query": query},
        tool_context=None,
    )
    return _format_result(result)


async def fivetran_list_connections() -> str:
    """List all Fivetran connectors (includes Google Sheets → BigQuery pipeline)."""
    tool = await _ft_tool("list_connections")
    result = await tool.run_async(
        args={"schema_file": tools.FIVETRAN_SCHEMA_FILES["list_connections"]},
        tool_context=None,
    )
    return _format_result(result)


async def fivetran_get_connection_details(connection_id: str) -> str:
    """Get Fivetran connector status, last sync time, and config.

    Args:
        connection_id: Fivetran connection ID from fivetran_list_connections.
    """
    tool = await _ft_tool("get_connection_details")
    result = await tool.run_async(
        args={
            "schema_file": tools.FIVETRAN_SCHEMA_FILES["get_connection_details"],
            "connection_id": connection_id,
        },
        tool_context=None,
    )
    return _format_result(result)


async def fivetran_get_connection_state(connection_id: str) -> str:
    """Get detailed per-table sync state for a Fivetran connector.

    Args:
        connection_id: Fivetran connection ID.
    """
    tool = await _ft_tool("get_connection_state")
    result = await tool.run_async(
        args={
            "schema_file": tools.FIVETRAN_SCHEMA_FILES["get_connection_state"],
            "connection_id": connection_id,
        },
        tool_context=None,
    )
    return _format_result(result)


async def fivetran_sync_connection(connection_id: str) -> str:
    """Trigger a Fivetran data sync. Confirm with the user before calling.

    Args:
        connection_id: Fivetran connection ID.
    """
    tool = await _ft_tool("sync_connection")
    result = await tool.run_async(
        args={
            "schema_file": tools.FIVETRAN_SCHEMA_FILES["sync_connection"],
            "connection_id": connection_id,
        },
        tool_context=None,
    )
    return _format_result(result)


async def fivetran_list_destinations() -> str:
    """List Fivetran warehouse destinations (e.g. BigQuery)."""
    tool = await _ft_tool("list_destinations")
    result = await tool.run_async(
        args={"schema_file": tools.FIVETRAN_SCHEMA_FILES["list_destinations"]},
        tool_context=None,
    )
    return _format_result(result)


def get_agent_tools() -> list:
    """Tools registered on the agent — names match MCP conventions."""
    agent_tools = [FunctionTool(bigquery_execute_sql_readonly)]
    if os.getenv("ENABLE_FIVETRAN_MCP", "true").lower() not in ("false", "0", "no"):
        agent_tools.extend([
            FunctionTool(fivetran_list_connections),
            FunctionTool(fivetran_get_connection_details),
            FunctionTool(fivetran_get_connection_state),
            FunctionTool(fivetran_sync_connection),
            FunctionTool(fivetran_list_destinations),
        ])
    return agent_tools
