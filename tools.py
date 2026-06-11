"""MCP toolset factories for AquaGuard (BigQuery + Fivetran)."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Optional

import google.auth
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import (
    StdioConnectionParams,
    StreamableHTTPConnectionParams,
)
from mcp import StdioServerParameters

load_dotenv()

BIGQUERY_MCP_URL = "https://bigquery.googleapis.com/mcp"
BIGQUERY_SCOPE = "https://www.googleapis.com/auth/bigquery"

# Operational Fivetran tools only — keeps context window manageable.
FIVETRAN_OPERATIONAL_TOOLS = [
    "list_connections",
    "get_connection_details",
    "get_connection_state",
    "sync_connection",
    "list_destinations",
    "get_destination_details",
    "get_account_info",
]

# Fivetran MCP requires schema_file on every tool call (server design).
FIVETRAN_SCHEMA_FILES = {
    "list_connections": "open-api-definitions/connections/list_connections.json",
    "get_connection_details": "open-api-definitions/connections/connection_details.json",
    "get_connection_state": "open-api-definitions/connections/connection_state.json",
    "sync_connection": "open-api-definitions/connections/sync_connection.json",
    "list_destinations": "open-api-definitions/destinations/list_destinations.json",
    "get_destination_details": "open-api-definitions/destinations/destination_details.json",
    "get_account_info": "open-api-definitions/account/get_account_info.json",
}


def get_project_id() -> str:
    """Resolve the active Google Cloud project ID."""
    project_id = (
        os.getenv("GOOGLE_CLOUD_PROJECT")
        or os.getenv("GCP_PROJECT")
        or os.getenv("BIGQUERY_PROJECT")
    )
    if project_id:
        return project_id

    _, default_project = google.auth.default(
        scopes=[BIGQUERY_SCOPE],
        quota_project_id=os.getenv("GOOGLE_CLOUD_PROJECT"),
    )
    if not default_project:
        raise ValueError(
            "GOOGLE_CLOUD_PROJECT is not set and Application Default Credentials "
            "did not resolve a project. Set GOOGLE_CLOUD_PROJECT in .env or run "
            "'gcloud auth application-default login'."
        )
    return default_project


def get_bigquery_auth_headers() -> dict[str, str]:
    """Build OAuth headers for the managed BigQuery remote MCP server."""
    resolved_project = get_project_id()

    credentials, _ = google.auth.default(
        scopes=[BIGQUERY_SCOPE],
        quota_project_id=resolved_project,
    )
    credentials.refresh(Request())

    return {
        "Authorization": f"Bearer {credentials.token}",
        "x-goog-user-project": resolved_project,
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }


def get_bigquery_mcp_toolset() -> McpToolset:
    """Connect to Google's managed remote BigQuery MCP server."""
    return McpToolset(
        connection_params=StreamableHTTPConnectionParams(
            url=BIGQUERY_MCP_URL,
            headers=get_bigquery_auth_headers(),
        ),
        tool_name_prefix="bigquery",
    )


def _resolve_fivetran_stdio_params() -> StdioServerParameters:
    """Resolve how to launch the Fivetran MCP server process."""
    api_key = os.getenv("FIVETRAN_API_KEY")
    api_secret = os.getenv("FIVETRAN_API_SECRET")
    if not api_key or not api_secret or api_key.startswith("your-"):
        raise ValueError(
            "FIVETRAN_API_KEY and FIVETRAN_API_SECRET must be set in .env. "
            "Generate credentials at https://fivetran.com/dashboard/user/api-config"
        )

    env = {
        "FIVETRAN_API_KEY": api_key,
        "FIVETRAN_API_SECRET": api_secret,
        "FIVETRAN_ALLOW_WRITES": os.getenv("FIVETRAN_ALLOW_WRITES", "true"),
    }

    server_path = os.getenv("FIVETRAN_MCP_SERVER_PATH")
    if server_path:
        return StdioServerParameters(
            command=os.getenv("FIVETRAN_MCP_PYTHON", "python3"),
            args=[server_path],
            env=env,
        )

    if shutil.which("uvx"):
        return StdioServerParameters(
            command="uvx",
            args=[
                "--from",
                "git+https://github.com/fivetran/fivetran-mcp",
                "fivetran-mcp",
            ],
            env=env,
        )

    # Fallback: pip-installed fivetran-mcp in the active venv
    venv_fivetran = Path(sys.executable).parent / "fivetran-mcp"
    if venv_fivetran.exists():
        return StdioServerParameters(command=str(venv_fivetran), args=[], env=env)

    if shutil.which("fivetran-mcp"):
        return StdioServerParameters(command="fivetran-mcp", args=[], env=env)

    raise ValueError(
        "Fivetran MCP server not found. Install one of:\n"
        "  1. uv (recommended): curl -LsSf https://astral.sh/uv/install.sh | sh\n"
        "  2. pip in venv:  pip install 'fivetran-mcp @ git+https://github.com/fivetran/fivetran-mcp'\n"
        "  3. clone repo and set FIVETRAN_MCP_SERVER_PATH=/path/to/fivetran-mcp/server.py"
    )


def get_fivetran_mcp_toolset() -> McpToolset:
    """Connect to the official Fivetran MCP server via stdio."""
    return McpToolset(
        connection_params=StdioConnectionParams(
            server_params=_resolve_fivetran_stdio_params(),
            timeout=30.0,
        ),
        tool_filter=FIVETRAN_OPERATIONAL_TOOLS,
        tool_name_prefix="fivetran",
    )


def get_bigquery_dataset() -> str:
    return os.getenv("BIGQUERY_DATASET", "google_sheets")
