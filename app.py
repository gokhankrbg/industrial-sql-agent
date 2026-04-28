"""
Industrial SQL Agent -- Streamlit Frontend
============================================
A clean, professional interface for asking natural language questions
about industrial manufacturing data.

Usage:
    streamlit run app.py
"""

import os
import io
import sys
import re
import streamlit as st
from contextlib import redirect_stdout
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()


# --- Page Configuration -----------------------------------------------------

st.set_page_config(
    page_title="Industrial SQL Agent",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Custom Styling ----------------------------------------------------------

st.markdown("""
<style>
    /* Main header styling */
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        margin-bottom: 0;
        color: #E8E8E8;
    }
    .subtitle {
        font-size: 1.1rem;
        color: #888;
        margin-top: -8px;
        margin-bottom: 24px;
    }

    /* Status badges */
    .badge-safe {
        background-color: #1a3d2a;
        color: #4ade80;
        padding: 4px 12px;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 600;
        display: inline-block;
    }
    .badge-blocked {
        background-color: #3d1a1a;
        color: #f87171;
        padding: 4px 12px;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 600;
        display: inline-block;
    }
    .badge-error {
        background-color: #3d2e1a;
        color: #fbbf24;
        padding: 4px 12px;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 600;
        display: inline-block;
    }

    /* Connection indicator */
    .conn-online {
        color: #4ade80;
        font-weight: 600;
    }
    .conn-offline {
        color: #f87171;
        font-weight: 600;
    }

    /* Metric card */
    .stat-label {
        font-size: 0.8rem;
        color: #888;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .stat-value {
        font-size: 1.4rem;
        font-weight: 700;
        color: #E8E8E8;
    }

    /* Timing pill */
    .timing {
        color: #888;
        font-size: 0.85rem;
    }

    /* Sample question buttons */
    div.stButton > button {
        text-align: left;
        width: 100%;
    }

    /* Separator */
    .separator {
        border-top: 1px solid #333;
        margin: 16px 0;
    }
</style>
""", unsafe_allow_html=True)


# --- Helper Functions --------------------------------------------------------

def check_db_connection() -> bool:
    """Test if PostgreSQL is reachable."""
    try:
        db_user = os.getenv("POSTGRES_USER", "admin")
        db_password = os.getenv("POSTGRES_PASSWORD", "industrial_secret_2024")
        db_host = os.getenv("POSTGRES_HOST", "localhost")
        db_port = os.getenv("POSTGRES_PORT", "5432")
        db_name = os.getenv("POSTGRES_DB", "industrial_db")
        uri = f"postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        engine = create_engine(uri)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        engine.dispose()
        return True
    except Exception:
        return False


@st.cache_data(ttl=300)
def get_db_stats() -> dict:
    """Fetch row counts for each table. Cached for 5 minutes."""
    try:
        db_user = os.getenv("POSTGRES_USER", "admin")
        db_password = os.getenv("POSTGRES_PASSWORD", "industrial_secret_2024")
        db_host = os.getenv("POSTGRES_HOST", "localhost")
        db_port = os.getenv("POSTGRES_PORT", "5432")
        db_name = os.getenv("POSTGRES_DB", "industrial_db")
        uri = f"postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        engine = create_engine(uri)
        stats = {}
        with engine.connect() as conn:
            for table in ["machines", "production_logs", "maintenance_records", "quality_checks"]:
                result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                stats[table] = result.scalar()
        engine.dispose()
        return stats
    except Exception:
        return {}


@st.cache_resource
def load_agent():
    """Initialize the SQL Agent once and cache it across reruns."""
    # Capture stdout during agent init to avoid printing to the UI
    capture = io.StringIO()
    with redirect_stdout(capture):
        from agent import IndustrialSQLAgent
        agent = IndustrialSQLAgent()
    return agent


def strip_ansi_codes(text: str) -> str:
    """Remove ANSI color codes from text."""
    ansi_escape = re.compile(r'\x1b\[[0-9;]*m')
    return ansi_escape.sub('', text)


def run_agent_query(agent, question: str) -> tuple:
    """
    Run the agent and capture both the result dict and the verbose
    reasoning output (which the agent prints to stdout).
    """
    capture = io.StringIO()
    with redirect_stdout(capture):
        result = agent.ask(question)
    reasoning = capture.getvalue()
    return result, strip_ansi_codes(reasoning)


def render_safety_badge(safety: dict) -> str:
    """Return an HTML badge for the safety status."""
    if safety.get("is_safe"):
        return '<span class="badge-safe">SAFE -- Read-only query</span>'
    elif safety.get("blocked_keyword"):
        keyword = safety["blocked_keyword"]
        return f'<span class="badge-blocked">BLOCKED -- Contains {keyword}</span>'
    else:
        return '<span class="badge-error">ERROR</span>'


# --- Session State Initialization --------------------------------------------

if "history" not in st.session_state:
    st.session_state.history = []

if "sample_question" not in st.session_state:
    st.session_state.sample_question = ""


# --- Sidebar -----------------------------------------------------------------

SAMPLE_QUESTIONS = [
    "What is the average temperature across all machines?",
    "Which machine had the highest defect rate in November 2025?",
    "Show me the top 5 most expensive maintenance events",
    "How many parts were produced during night shifts vs day shifts?",
    "Compare average cycle time between Hydraulic and Servo press types",
]

with st.sidebar:
    st.markdown("### About")
    st.markdown(
        "This tool lets you query an industrial manufacturing database "
        "using plain English. A LangChain SQL Agent translates your "
        "questions into SQL, executes them safely against PostgreSQL, "
        "and returns the results with full transparency."
    )

    st.markdown('<div class="separator"></div>', unsafe_allow_html=True)

    # Connection status
    st.markdown("### Connection")
    db_online = check_db_connection()
    if db_online:
        st.markdown('<span class="conn-online">Connected to PostgreSQL</span>',
                    unsafe_allow_html=True)
    else:
        st.markdown('<span class="conn-offline">Database unreachable</span>',
                    unsafe_allow_html=True)
        st.code("docker-compose up -d", language="bash")
        st.caption("Start the database container and refresh this page.")

    st.markdown('<div class="separator"></div>', unsafe_allow_html=True)

    # Database statistics
    st.markdown("### Database Statistics")
    if db_online:
        stats = get_db_stats()
        if stats:
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Machines", f"{stats.get('machines', 0):,}")
                st.metric("Maintenance", f"{stats.get('maintenance_records', 0):,}")
            with col2:
                st.metric("Production Logs", f"{stats.get('production_logs', 0):,}")
                st.metric("Quality Checks", f"{stats.get('quality_checks', 0):,}")
        else:
            st.caption("Could not load statistics.")
    else:
        st.caption("Database offline -- statistics unavailable.")

    st.markdown('<div class="separator"></div>', unsafe_allow_html=True)

    # Sample questions
    st.markdown("### Sample Questions")
    for q in SAMPLE_QUESTIONS:
        if st.button(q, key=f"sample_{q[:20]}", use_container_width=True):
            st.session_state.sample_question = q


# --- Main Area ---------------------------------------------------------------

st.markdown('<p class="main-title">Industrial SQL Agent</p>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Ask questions about manufacturing data in plain English</p>',
            unsafe_allow_html=True)

# Input area
col_input, col_btn = st.columns([5, 1])

# Use sample question if one was clicked, otherwise use empty string
default_value = st.session_state.sample_question
if default_value:
    st.session_state.sample_question = ""  # Reset after use

with col_input:
    question = st.text_input(
        "Your question",
        value=default_value,
        placeholder="e.g., What is the average temperature across all machines?",
        label_visibility="collapsed",
    )

with col_btn:
    ask_clicked = st.button("Ask", type="primary", use_container_width=True)


# --- Process Question --------------------------------------------------------

if ask_clicked and question.strip():
    if not db_online:
        st.error(
            "Cannot connect to PostgreSQL. "
            "Make sure the database is running: `docker-compose up -d`"
        )
    else:
        try:
            agent = load_agent()
        except Exception as e:
            st.error(f"Failed to initialize the SQL Agent: {str(e)}")
            st.stop()

        # Run the query with a spinner
        with st.spinner("Analyzing your question and generating SQL..."):
            try:
                result, reasoning = run_agent_query(agent, question.strip())
            except Exception as e:
                st.error(f"An error occurred while processing your question: {str(e)}")
                st.stop()

        # Check if the result contains an error
        is_error = result.get("result", "").startswith("Error:")

        if is_error:
            st.error(result["result"])
        else:
            # a. Generated SQL query
            st.markdown("#### Generated SQL")
            sql = result.get("sql_query", "N/A")
            if sql and sql not in ("N/A", "Could not extract SQL query."):
                st.code(sql, language="sql")
            else:
                st.caption("SQL query could not be extracted from the agent's response.")

            # b. Safety status badge
            safety = result.get("safety_status", {})
            st.markdown(render_safety_badge(safety), unsafe_allow_html=True)

            # c. Agent's answer
            st.markdown("#### Answer")
            st.markdown(result.get("result", "No answer generated."))

            # d. Execution time
            elapsed = result.get("execution_time_ms", 0)
            st.markdown(f'<span class="timing">Completed in {elapsed:,.0f}ms</span>',
                        unsafe_allow_html=True)

            # e. Reasoning steps (expandable)
            if reasoning.strip():
                with st.expander("Show reasoning steps"):
                    st.text(reasoning)

        # Save to history (keep last 5)
        st.session_state.history.insert(0, {
            "question": question.strip(),
            "sql_query": result.get("sql_query", "N/A"),
            "result": result.get("result", ""),
            "execution_time_ms": result.get("execution_time_ms", 0),
            "safety_status": result.get("safety_status", {}),
        })
        st.session_state.history = st.session_state.history[:5]

elif ask_clicked and not question.strip():
    st.warning("Please enter a question before clicking Ask.")


# --- History -----------------------------------------------------------------

if st.session_state.history:
    st.markdown("---")
    with st.expander(f"Previous Questions ({len(st.session_state.history)})"):
        for i, entry in enumerate(st.session_state.history):
            st.markdown(f"**{i + 1}. {entry['question']}**")

            sql = entry.get("sql_query", "N/A")
            if sql and sql not in ("N/A", "Could not extract SQL query."):
                st.code(sql, language="sql")

            safety = entry.get("safety_status", {})
            st.markdown(render_safety_badge(safety), unsafe_allow_html=True)

            answer = entry.get("result", "")
            if answer:
                st.markdown(answer)

            elapsed = entry.get("execution_time_ms", 0)
            st.caption(f"Completed in {elapsed:,.0f}ms")

            if i < len(st.session_state.history) - 1:
                st.markdown("---")
