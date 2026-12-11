import os
import re
import json
from collections import deque
from typing import Dict, List, Tuple

import requests
import streamlit as st
from ddgs import DDGS
from groq import Groq

# ============================================================
# AI CAREER ADVISOR AGENT
# Single-agent workflow: Plan -> Search tools -> BFS -> Synthesize
# ============================================================

APP_TITLE = "CareerPilot AI"
MODEL_ID = "openai/gpt-oss-120b"

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- UI ----------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

    :root { color-scheme: dark; }

    .stApp {
        background:
          radial-gradient(circle at 12% 0%, rgba(88, 70, 180, .20), transparent 30%),
          radial-gradient(circle at 95% 8%, rgba(28, 126, 180, .14), transparent 28%),
          #080d19;
        color: #eef2ff;
        font-family: 'DM Sans', sans-serif;
    }

    h1, h2, h3 { 
        font-family: 'Space Grotesk', sans-serif !important;
        color: #f8fafc !important;
    }

    /* Sidebar: force readable light text on the dark sidebar */
    [data-testid="stSidebar"] {
        background: #0d1425;
        border-right: 1px solid #26334c;
    }
    [data-testid="stSidebar"] * {
        color: #e7edff !important;
    }
    [data-testid="stSidebar"] .stCaption,
    [data-testid="stSidebar"] small {
        color: #aebbd2 !important;
    }

    /* Form labels and help text */
    [data-testid="stWidgetLabel"] *,
    .stTextInput label,
    .stTextArea label,
    .stSelectbox label,
    .stMarkdown p,
    .stMarkdown li {
        color: #e7edff;
    }

    /* IMPORTANT: white input backgrounds need DARK typed text */
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stChatInput"] textarea,
    [data-baseweb="input"] input,
    [data-baseweb="textarea"] textarea {
        background: #ffffff !important;
        color: #111827 !important;
        -webkit-text-fill-color: #111827 !important;
        caret-color: #111827 !important;
        border: 1px solid #cbd5e1 !important;
        opacity: 1 !important;
    }

    /* Placeholder remains visible but softer than typed text */
    [data-testid="stTextInput"] input::placeholder,
    [data-testid="stTextArea"] textarea::placeholder,
    [data-testid="stChatInput"] textarea::placeholder,
    [data-baseweb="input"] input::placeholder,
    [data-baseweb="textarea"] textarea::placeholder {
        color: #64748b !important;
        -webkit-text-fill-color: #64748b !important;
        opacity: 1 !important;
    }

    /* Selectbox selected value */
    [data-testid="stSelectbox"] [data-baseweb="select"] > div {
        background: #ffffff !important;
        color: #111827 !important;
        border-color: #cbd5e1 !important;
    }
    [data-testid="stSelectbox"] [data-baseweb="select"] *,
    [data-testid="stSelectbox"] [data-baseweb="select"] input {
        color: #111827 !important;
        -webkit-text-fill-color: #111827 !important;
    }

    /* Dropdown menu options */
    [role="listbox"],
    [role="option"] {
        background: #ffffff !important;
        color: #111827 !important;
    }
    [role="option"] * {
        color: #111827 !important;
    }

    /* Keep form labels bright while inputs stay white */
    [data-testid="stForm"] label,
    [data-testid="stForm"] [data-testid="stWidgetLabel"] {
        color: #e7edff !important;
    }

    .hero {
        padding: 1.5rem 1.7rem;
        border: 1px solid #273553;
        border-radius: 22px;
        background: linear-gradient(120deg, rgba(76,64,160,.28), rgba(16,104,140,.15));
        margin-bottom: 1.2rem;
    }
    .eyebrow {
        color: #a5b4fc !important;
        letter-spacing: .13em;
        font-size: .76rem;
        font-weight: 700;
    }
    .muted { color: #a8b3c7 !important; }
    .panel {
        border: 1px solid #26334c;
        background: rgba(16,24,42,.82);
        padding: 1rem 1.1rem;
        border-radius: 16px;
        height: 100%;
    }
    .tag {
        display: inline-block;
        border: 1px solid #485a86;
        color: #c7d2fe !important;
        background: #18233d;
        border-radius: 999px;
        padding: .22rem .65rem;
        margin: .15rem .18rem .15rem 0;
        font-size: .78rem;
    }
    div.stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #6657d9, #287fb4);
        border: 0;
        color: #ffffff !important;
        font-weight: 700;
        border-radius: 11px;
        min-height: 2.8rem;
    }
    a { color: #9cc8ff !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------- Search tools -----------------------
def duckduckgo_search(query: str, max_results: int = 5) -> List[dict]:
    """Search the web using the DDGS metasearch package."""
    try:
        with DDGS() as ddgs:
            rows = list(ddgs.text(query, max_results=max_results))
        return [
            {
                "title": row.get("title", "Untitled"),
                "url": row.get("href") or row.get("url") or "",
                "snippet": row.get("body", ""),
                "source": "DuckDuckGo",
            }
            for row in rows
        ]
    except Exception as exc:
        return [{"title": "DuckDuckGo search unavailable", "url": "", "snippet": str(exc), "source": "DuckDuckGo"}]


def google_search(query: str, max_results: int = 5) -> List[dict]:
    """Optional Google Programmable Search. Requires existing API access, API key and CX."""
    api_key = os.getenv("GOOGLE_API_KEY", "")
    cx = os.getenv("GOOGLE_CSE_ID", "")
    if not api_key or not cx:
        return []
    try:
        response = requests.get(
            "https://www.googleapis.com/customsearch/v1",
            params={"key": api_key, "cx": cx, "q": query, "num": min(max_results, 10)},
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        return [
            {
                "title": item.get("title", "Untitled"),
                "url": item.get("link", ""),
                "snippet": item.get("snippet", ""),
                "source": "Google",
            }
            for item in payload.get("items", [])
        ]
    except Exception as exc:
        return [{"title": "Google search unavailable", "url": "", "snippet": str(exc), "source": "Google"}]


def run_search_tools(queries: List[str], max_each: int = 4) -> List[dict]:
    """Agent tool execution: use DDG always and Google when configured."""
    collected = []
    seen = set()
    for query in queries[:3]:
        results = duckduckgo_search(query, max_each)
        results += google_search(query, max_each)
        for item in results:
            url = item.get("url", "")
            key = url or (item.get("title", "") + item.get("snippet", "")[:80])
            if key and key not in seen:
                seen.add(key)
                collected.append(item)
    return collected[:18]


# ---------------------- BFS career graph ----------------------
CAREER_GRAPH: Dict[str, List[str]] = {
    "python": ["programming", "data analysis", "machine learning", "backend development"],
    "javascript": ["programming", "web development"],
    "html": ["web development"],
    "css": ["web development"],
    "sql": ["data analysis", "database development"],
    "excel": ["data analysis", "business analysis"],
    "statistics": ["data analysis", "machine learning", "data science"],
    "mathematics": ["machine learning", "data science", "cybersecurity"],
    "networking": ["cybersecurity", "cloud computing", "IT support"],
    "linux": ["cybersecurity", "cloud computing", "devops"],
    "communication": ["business analysis", "project management", "digital marketing"],
    "design": ["ui ux design", "graphic design"],
    "programming": ["software engineer", "backend developer"],
    "data analysis": ["data analyst", "business analyst", "data science"],
    "machine learning": ["ai engineer", "machine learning engineer", "data science"],
    "web development": ["frontend developer", "full stack developer"],
    "backend development": ["backend developer", "full stack developer"],
    "database development": ["database administrator", "data engineer"],
    "business analysis": ["business analyst", "product manager"],
    "cybersecurity": ["cybersecurity analyst", "security engineer"],
    "cloud computing": ["cloud engineer", "devops engineer"],
    "it support": ["IT support specialist", "system administrator"],
    "ui ux design": ["ui ux designer", "product designer"],
    "graphic design": ["graphic designer", "digital content designer"],
    "data science": ["data scientist", "research analyst"],
    "software engineer": ["software architect"],
    "frontend developer": ["full stack developer"],
    "backend developer": ["full stack developer", "software architect"],
    "data analyst": ["data scientist", "analytics engineer"],
    "ai engineer": ["ai researcher", "machine learning engineer"],
}

CAREER_NODES = {
    "software engineer", "backend developer", "full stack developer",
    "frontend developer", "data analyst", "data scientist", "ai engineer",
    "machine learning engineer", "cybersecurity analyst", "security engineer",
    "cloud engineer", "devops engineer", "business analyst", "product manager",
    "ui ux designer", "product designer", "graphic designer", "data engineer",
    "database administrator", "IT support specialist", "system administrator",
    "software architect", "ai researcher", "analytics engineer", "research analyst",
    "digital content designer",
}


def normalize_terms(text: str) -> List[str]:
    parts = re.split(r"[,;\n]+", (text or "").lower())
    return [p.strip() for p in parts if p.strip()]


def bfs_career_paths(start_nodes: List[str], max_depth: int = 4) -> List[Tuple[str, List[str]]]:
    """
    Breadth-First Search over the skill-to-career graph.
    Returns shortest discovered paths from supplied skills to career-role nodes.
    """
    queue = deque()
    visited_depth = {}
    paths = []

    for node in start_nodes:
        node = node.lower().strip()
        if node in CAREER_GRAPH or node in CAREER_NODES:
            queue.append((node, [node], 0))
            visited_depth[node] = 0

    while queue:
        node, path, depth = queue.popleft()
        if node in CAREER_NODES and len(path) > 1:
            paths.append((node, path))
        if depth >= max_depth:
            continue

        for neighbor in CAREER_GRAPH.get(node, []):
            next_depth = depth + 1
            if neighbor not in visited_depth or next_depth < visited_depth[neighbor]:
                visited_depth[neighbor] = next_depth
                queue.append((neighbor, path + [neighbor], next_depth))

    # Keep the shortest route per career role.
    shortest = {}
    for role, path in paths:
        if role not in shortest or len(path) < len(shortest[role]):
            shortest[role] = path
    return sorted(shortest.items(), key=lambda item: (len(item[1]), item[0]))[:10]


def infer_start_nodes(skills: str, interests: str) -> List[str]:
    candidates = normalize_terms(skills) + normalize_terms(interests)
    aliases = {
        "ai": "machine learning", "artificial intelligence": "machine learning",
        "ml": "machine learning", "data": "data analysis",
        "web": "web development", "cyber security": "cybersecurity",
        "network": "networking", "ui/ux": "ui ux design",
    }
    normalized = []
    for term in candidates:
        mapped = aliases.get(term, term)
        if mapped in CAREER_GRAPH or mapped in CAREER_NODES:
            normalized.append(mapped)
        else:
            # Match common skill mentions inside longer phrases.
            for known in CAREER_GRAPH:
                if known in term and known not in normalized:
                    normalized.append(known)
    return list(dict.fromkeys(normalized))[:8]


# ----------------------- Agent orchestration ------------------
def make_search_queries(education: str, skills: str, interests: str, goal: str) -> List[str]:
    focus = goal.strip() or interests.strip() or "entry level career options"
    return [
        f"{focus} career skills roadmap entry level 2026",
        f"{focus} job roles required skills education pathways",
        f"{interests or focus} beginner projects portfolio learning resources",
    ]


def generate_advice(profile: dict, search_results: List[dict], bfs_paths: List[Tuple[str, List[str]]], api_key: str) -> str:
    client = Groq(api_key=api_key)
    compact_results = [
        {"title": r["title"], "url": r["url"], "snippet": r["snippet"], "source": r["source"]}
        for r in search_results[:14]
        if r.get("snippet") or r.get("title")
    ]
    path_text = [
        {"career": role, "shortest_skill_path": " → ".join(path)}
        for role, path in bfs_paths[:10]
    ]

    system_prompt = """
You are CareerPilot, a careful and practical AI career-advising agent.
Use the user's supplied profile, search observations, and BFS career paths.
Do not invent job-market statistics, salaries, guaranteed outcomes, or credentials.
Distinguish verified search observations from general guidance. If search evidence is weak,
say so and suggest what to verify. Treat career suggestions as options, not guarantees.
Give age-appropriate educational guidance. Do not pressure the user into expensive courses.
Return a clear report with these sections:
1. Profile understanding
2. Top 3 suitable career directions (explain why each fits)
3. Skills the user already has / skill gaps
4. A realistic 30-day starter roadmap
5. Three beginner portfolio projects
6. Education and credential considerations
7. What to verify next
8. Sources (use only supplied URLs; do not fabricate links)
Be concise, specific, encouraging, and transparent about uncertainty.
"""
    user_payload = {
        "profile": profile,
        "bfs_career_paths": path_text,
        "web_search_observations": compact_results,
    }
    response = client.chat.completions.create(
        model=MODEL_ID,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
        ],
        temperature=0.4,
        max_completion_tokens=3500,
    )
    return response.choices[0].message.content or "The agent did not return a response."


# ---------------------------- Sidebar -------------------------
with st.sidebar:
    st.markdown("## 🧭 CareerPilot AI")
    st.caption("Single-agent career guidance system")
    st.markdown("---")
    st.markdown("### Agent workflow")
    st.markdown("1. Understand profile\n2. Plan research queries\n3. Search with tools\n4. Explore career graph using BFS\n5. Generate evidence-aware guidance")
    st.markdown("---")
    st.markdown("**Model**")
    st.code(MODEL_ID, language="text")
    st.caption("Add API keys in Streamlit secrets. Never commit keys to GitHub.")
    st.markdown("---")
    st.caption("Career guidance is informational. Verify education and job requirements with official institutions and employers.")

# ----------------------------- Main ---------------------------
st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">AGENTIC AI • CAREER INTELLIGENCE</div>
      <h1 style="margin:.35rem 0 .25rem 0;">Find a direction. Build a path.</h1>
      <p class="muted" style="font-size:1.02rem;margin:0;">
        Share your background. Your AI agent researches career directions, explores skill pathways
        with BFS, and builds a practical next-step plan.
      </p>
    </div>
    """,
    unsafe_allow_html=True,
)

col_a, col_b = st.columns([1.15, 0.85], gap="large")
with col_a:
    st.markdown("### Your profile")
    with st.form("career_profile_form"):
        name = st.text_input("Name (optional)", placeholder="How should we address you?")
        education = st.text_input("Education", placeholder="e.g. ICS, BS Computer Science, high school")
        skills = st.text_area("Current skills", placeholder="e.g. Python beginner, HTML, communication", height=95)
        interests = st.text_area("Interests", placeholder="e.g. AI, cybersecurity, business, design", height=85)
        experience = st.selectbox("Experience level", ["Student / Beginner", "Some projects", "Internship / Work experience", "Experienced"])
        goal = st.text_input("Career goal (optional)", placeholder="e.g. AI Engineer, Data Analyst, not sure yet")
        location = st.text_input("Country or region (optional)", placeholder="e.g. Pakistan")
        submitted = st.form_submit_button("🚀 Analyze my career path", type="primary", use_container_width=True)

with col_b:
    st.markdown("### What the agent evaluates")
    st.markdown(
        """
        <div class="panel">
          <p><b>01 · Profile fit</b><br><span class="muted">Connects your education, interests and current skills.</span></p>
          <p><b>02 · Live research</b><br><span class="muted">Looks for current role requirements and learning resources.</span></p>
          <p><b>03 · BFS exploration</b><br><span class="muted">Finds short skill-to-career routes in a small career graph.</span></p>
          <p><b>04 · Action plan</b><br><span class="muted">Creates a starter roadmap and portfolio project ideas.</span></p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.info("Tip: Be specific about skills. You can write beginner-level skills; you do not need professional experience.")

if submitted:
    if not education.strip() or not skills.strip() or not interests.strip():
        st.warning("Please enter at least your education, current skills, and interests.")
        st.stop()

    # Secrets can be supplied via Streamlit Cloud Settings > Secrets,
    # or environment variables when running locally.
    groq_key = ""
    try:
        groq_key = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        groq_key = ""
    groq_key = groq_key or os.getenv("GROQ_API_KEY", "")

    if not groq_key:
        st.error("GROQ_API_KEY is missing. Add it to Streamlit Secrets before running the agent.")
        st.stop()

    profile = {
        "name": name.strip() or "Not provided",
        "education": education.strip(),
        "skills": skills.strip(),
        "interests": interests.strip(),
        "experience_level": experience,
        "career_goal": goal.strip() or "Explore suitable career directions",
        "region": location.strip() or "Not specified",
    }

    st.markdown("---")
    st.markdown("## Agent activity")
    activity = st.status("The agent is planning its research...", expanded=True)
    try:
        queries = make_search_queries(education, skills, interests, goal)
        activity.write("**Step 1 — Plan:** Created focused career research queries.")
        activity.write("**Step 2 — Tools:** Searching with DuckDuckGo and optional Google Custom Search.")
        results = run_search_tools(queries)
        activity.write(f"Collected {len(results)} search observations.")

        starts = infer_start_nodes(skills, interests)
        paths = bfs_career_paths(starts)
        activity.write(f"**Step 3 — BFS:** Explored the career graph from: {', '.join(starts) if starts else 'no recognized graph skills'}.")
        activity.write(f"Found {len(paths)} candidate career paths.")
        activity.write("**Step 4 — Synthesis:** Asking GPT-OSS-120B to evaluate the profile and evidence.")
        advice = generate_advice(profile, results, paths, groq_key)
        activity.update(label="Career analysis completed", state="complete", expanded=False)

        st.session_state["career_advice"] = advice
        st.session_state["career_sources"] = results
        st.session_state["career_paths"] = paths
        st.session_state["career_profile"] = profile
    except Exception as exc:
        activity.update(label="Agent run failed", state="error", expanded=True)
        st.error(f"Agent error: {exc}")
        st.caption("Check that your API key is valid, dependencies installed, and search access available.")

if "career_advice" in st.session_state:
    st.markdown("---")
    st.markdown("## Your career guidance")
    st.markdown(st.session_state["career_advice"])

    paths = st.session_state.get("career_paths", [])
    if paths:
        with st.expander("View BFS career paths"):
            st.caption("BFS explores the configured skill graph and returns shortest discovered paths. It is a learning aid, not a prediction of job eligibility.")
            for role, path in paths:
                st.write(f"**{role.title()}**")
                st.code(" → ".join(path), language="text")

    sources = st.session_state.get("career_sources", [])
    if sources:
        with st.expander(f"View research sources ({len(sources)})"):
            for item in sources:
                if item.get("url"):
                    st.markdown(f"- [{item.get('title', 'Source')}]({item['url']}) — {item.get('source', 'Web')}")
                    if item.get("snippet"):
                        st.caption(item["snippet"])
                else:
                    st.write(f"- {item.get('title')}: {item.get('snippet')}")

    st.download_button(
        "⬇️ Download career report",
        data=st.session_state["career_advice"],
        file_name="career_advisor_report.md",
        mime="text/markdown",
        use_container_width=False,
    )

st.markdown("---")
st.caption("CareerPilot AI • Built with Streamlit, Groq GPT-OSS-120B, DuckDuckGo, optional Google Custom Search, and BFS.")
