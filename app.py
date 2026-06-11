"""AquaGuard — Streamlit chat UI over the ADK agent."""

from __future__ import annotations

import asyncio
import importlib
import sys
import uuid
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

load_dotenv()

_PKG_DIR = Path(__file__).resolve().parent
_PARENT = _PKG_DIR.parent
if str(_PARENT) not in sys.path:
    sys.path.insert(0, str(_PARENT))

_AGENT_MODULE = importlib.import_module(f"{_PKG_DIR.name}.agent")
_ROOT_AGENT = _AGENT_MODULE.root_agent
_APP_NAME = "AquaGuard"

SAMPLE_PROMPTS = [
    "Analyze Chennai",
    "Which city is at highest risk?",
    "Compare Chennai and Jaipur",
    "Verify data freshness and analyze Hyderabad",
    "Show intervention plan for Bengaluru",
]


def _page_css() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(165deg, #0c1929 0%, #0f2744 45%, #0a1628 100%);
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0f2744 0%, #0c1929 100%);
            border-right: 1px solid rgba(56, 189, 248, 0.15);
        }
        .aq-hero {
            padding: 0.25rem 0 1.25rem 0;
        }
        .aq-hero h1 {
            font-size: 2.1rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            margin: 0;
            background: linear-gradient(90deg, #7dd3fc, #38bdf8, #22d3ee);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .aq-hero p {
            color: #94a3b8;
            font-size: 1.05rem;
            margin: 0.35rem 0 0 0;
            max-width: 42rem;
        }
        .aq-badge {
            display: inline-block;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            color: #38bdf8;
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-radius: 999px;
            padding: 0.2rem 0.65rem;
            margin-bottom: 0.75rem;
        }
        .aq-tool-pill {
            display: inline-block;
            font-size: 0.75rem;
            background: rgba(14, 165, 233, 0.15);
            color: #7dd3fc;
            border: 1px solid rgba(56, 189, 248, 0.25);
            border-radius: 6px;
            padding: 0.15rem 0.5rem;
            margin: 0.15rem 0.25rem 0.15rem 0;
        }
        div[data-testid="stChatMessage"] {
            background: rgba(30, 41, 59, 0.55);
            border: 1px solid rgba(148, 163, 184, 0.12);
            border-radius: 12px;
        }
        .stChatInput textarea {
            border-radius: 12px !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _init_session() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    if "user_id" not in st.session_state:
        st.session_state.user_id = "aquaguard-user"
    if "runner" not in st.session_state:
        st.session_state.runner = InMemoryRunner(
            agent=_ROOT_AGENT,
            app_name=_APP_NAME,
        )


def _text_from_event(event) -> str:
    if not event.content or not event.content.parts:
        return ""
    parts = []
    for part in event.content.parts:
        if part.text and not getattr(part, "thought", False):
            parts.append(part.text)
    return "".join(parts)


async def _run_agent_async(prompt: str) -> tuple[str, list[str]]:
    runner: InMemoryRunner = st.session_state.runner
    user_id = st.session_state.user_id
    session_id = st.session_state.session_id

    session = await runner.session_service.get_session(
        app_name=_APP_NAME,
        user_id=user_id,
        session_id=session_id,
    )
    if session is None:
        await runner.session_service.create_session(
            app_name=_APP_NAME,
            user_id=user_id,
            session_id=session_id,
        )

    message = types.Content(role="user", parts=[types.Part(text=prompt)])
    tools_used: list[str] = []
    response_text = ""

    async for event in runner.run_async(
        user_id=user_id,
        session_id=session_id,
        new_message=message,
    ):
        for call in event.get_function_calls():
            name = call.name or "tool"
            if name not in tools_used:
                tools_used.append(name)

        if event.is_final_response() and event.author and event.author != "user":
            text = _text_from_event(event)
            if text:
                response_text = text

    return response_text or "No response generated. Try again or check your configuration.", tools_used


def _run_agent(prompt: str) -> tuple[str, list[str]]:
    return asyncio.run(_run_agent_async(prompt))


def _render_sidebar() -> None:
    with st.sidebar:
        st.markdown("### Quick prompts")
        st.caption("Click to send a sample question to the agent.")
        for sample in SAMPLE_PROMPTS:
            if st.button(sample, use_container_width=True, key=f"sample-{sample}"):
                st.session_state.pending_prompt = sample

        st.divider()
        st.markdown("**Stack**")
        st.markdown(
            "- Gemini (Google ADK)\n"
            "- BigQuery MCP\n"
            "- Fivetran MCP"
        )
        st.divider()
        if st.button("New conversation", use_container_width=True):
            st.session_state.messages = []
            st.session_state.session_id = str(uuid.uuid4())
            st.rerun()


def main() -> None:
    st.set_page_config(
        page_title="AquaGuard",
        page_icon="💧",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _page_css()
    _init_session()
    _render_sidebar()

    col_main, _ = st.columns([3, 1])
    with col_main:
        st.markdown(
            '<div class="aq-hero">'
            '<span class="aq-badge">Fivetran Track · Google Cloud Rapid Agent Hackathon</span>'
            "<h1>💧 AquaGuard</h1>"
            "<p>Predict water shortages before communities are affected. "
            "Grounded in BigQuery analytics and Fivetran pipeline health.</p>"
            "</div>",
            unsafe_allow_html=True,
        )

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("tools"):
                with st.expander("Tools invoked", expanded=False):
                    st.markdown(
                        " ".join(
                            f'<span class="aq-tool-pill">{t}</span>'
                            for t in msg["tools"]
                        ),
                        unsafe_allow_html=True,
                    )

    prompt = st.session_state.pop("pending_prompt", None)
    if chat_input := st.chat_input("Ask about city water risk, interventions, or data freshness…"):
        prompt = chat_input

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Checking pipeline health and analyzing BigQuery data…"):
                try:
                    response, tools = _run_agent(prompt)
                except Exception as exc:
                    response = f"**Error:** {exc}"
                    tools = []

            st.markdown(response)
            if tools:
                with st.expander("Tools invoked", expanded=True):
                    st.markdown(
                        " ".join(
                            f'<span class="aq-tool-pill">{t}</span>' for t in tools
                        ),
                        unsafe_allow_html=True,
                    )

        st.session_state.messages.append(
            {"role": "assistant", "content": response, "tools": tools}
        )
        st.rerun()


if __name__ == "__main__":
    main()
