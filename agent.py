"""AquaGuard root agent — water risk analysis with BigQuery and Fivetran MCP."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import LlmAgent

from . import agent_tools, tools

load_dotenv()

MODEL = os.getenv("AQUAGUARD_MODEL", "gemini-2.5-flash")
PROJECT_ID = tools.get_project_id()
DATASET = tools.get_bigquery_dataset()


def _load_instruction() -> str:
    instruction_path = Path(__file__).parent / "instruction.txt"
    template = instruction_path.read_text(encoding="utf-8")
    return template.format(project_id=PROJECT_ID, dataset=DATASET)


def _build_tools() -> list:
    """Register wrapper tools — MCP under the hood, params auto-injected."""
    return agent_tools.get_agent_tools()


root_agent = LlmAgent(
    name="AquaGuard",
    model=MODEL,
    description=(
        "AI agent that predicts water shortages and generates intervention plans "
        "before communities face water stress. Uses BigQuery for risk analysis "
        "and Fivetran MCP for data pipeline operations."
    ),
    instruction=_load_instruction(),
    tools=_build_tools(),
)
