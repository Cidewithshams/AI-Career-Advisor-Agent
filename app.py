
import os
import re
import json
import uuid
from collections import deque
from typing import List, Dict, Tuple

import requests
import streamlit as st
import streamlit.components.v1 as components
from ddgs import DDGS
from groq import Groq

from crewai import Agent, Crew, Task, Process, LLM, Memory
from crewai.tools import tool


# ============================================================
# CAREERPILOT AI — MULTI-AGENT CAREER INTELLIGENCE
# Groq GPT-OSS-120B + CrewAI + Memory + 3 custom tools
# ============================================================

APP_TITLE = "CareerPilot AI"
MODEL_ID = "openai/gpt-oss-120b"

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# API KEYS
# ============================================================

def get_secret(name: str, default: str = "") -> str:
    try:
        value = st.secrets.get(name, default)
        if value:
            return str(value)
    except Exception:
        pass
    return os.getenv(name, default)


GROQ_API_KEY = get_secret("GROQ_API_KEY")
GOOGLE_API_KEY = get_secret("GOOGLE_API_KEY")
GOOGLE_CSE_ID = get_secret("GOOGLE_CSE_ID")


# ============================================================
# 5-SECOND OPENING ANIMATION
# ============================================================

def render_brain_intro():
    intro_html = """
    <html>
    <body style="margin:0;background:transparent;">
    <script>
    (() => {
        try {
            const host = window.parent;
            if (host.__careerPilotIntroShown) return;
            host.__careerPilotIntroShown = true;

            const doc = host.document;
            const style = doc.createElement("style");

            style.textContent = `
                @keyframes cpFade {
                    0%, 82% { opacity: 1; visibility: visible; }
                    100% { opacity: 0; visibility: hidden; }
                }
                @keyframes cpPulse {
                    0%,100% { transform: scale(.94);
                        filter: drop-shadow(0 0 15px #38dfff); }
                    50% { transform: scale(1.05);
                        filter: drop-shadow(0 0 35px #a855f7); }
                }
                @keyframes cpText {
                    from { opacity: 0; letter-spacing: .6em; }
                    to { opacity: 1; letter-spacing: .25em; }
                }
                #cp-intro {
                    position: fixed;
                    inset: 0;
                    z-index: 2147483000;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    flex-direction: column;
                    background:
                      radial-gradient(circle at 50% 40%, #21145b, #080b1c 65%, #02040b);
                    color: white;
                    font-family: Arial, sans-serif;
                    animation: cpFade 5s ease forwards;
                }
                #cp-intro svg {
                    width: min(65vw, 420px);
                    animation: cpPulse 2s ease-in-out infinite;
                }
                #cp-intro h1 {
                    font-size: clamp(22px, 4vw, 38px);
                    letter-spacing: .25em;
                    animation: cpText 1s .3s both;
                }
                #cp-intro p {
                    color: #9edfff;
                    letter-spacing: .18em;
                    font-size: 11px;
                }
            `;

            doc.head.appendChild(style);

            const overlay = doc.createElement("div");
            overlay.id = "cp-intro";
            overlay.innerHTML = `
              <svg viewBox="0 0 400 300" role="img">
                <defs>
                  <linearGradient id="brainGlow">
                    <stop stop-color="#35dcff"/>
                    <stop offset=".5" stop-color="#9b6cff"/>
                    <stop offset="1" stop-color="#ff6bd6"/>
                  </linearGradient>
                </defs>
                <g fill="none" stroke="url(#brainGlow)"
                   stroke-width="4" stroke-linecap="round">
                  <path d="M200 55 C145 10 75 50 90 112
                    C40 150 75 220 125 220
                    C140 275 190 265 200 240
                    C210 265 260 275 275 220
                    C325 220 360 150 310 112
                    C325 50 255 10 200 55Z"/>
                  <path d="M200 55 V240 M90 112 L170 150
                    L125 220 M310 112 L230 150
                    L275 220 M170 150 L200 200
                    L230 150"/>
                  <path d="M130 70 L170 150
                    M270 70 L230 150
                    M125 220 L200 200 L275 220"/>
                </g>
                <g fill="#d9faff">
                  <circle cx="200" cy="55" r="6"/>
                  <circle cx="90" cy="112" r="6"/>
                  <circle cx="310" cy="112" r="6"/>
                  <circle cx="125" cy="220" r="6"/>
                  <circle cx="275" cy="220" r="6"/>
                  <circle cx="200" cy="200" r="7"/>
                </g>
              </svg>
              <h1>CAREERPILOT AI</h1>
              <p>THINK DEEPER • DISCOVER YOUR DIRECTION • BUILD YOUR FUTURE</p>
            `;

            doc.body.appendChild(overlay);

            host.setTimeout(() => {
                overlay.remove();
                style.remove();
            }, 5100);

        } catch (error) {
            // The app remains usable if the browser blocks the animation.
        }
    })();
    </script>
    </body>
    </html>
    """
    components.html(intro_html, height=0, width=0)


render_brain_intro()


# ============================================================
# THEMES AND CSS
# ============================================================

THEMES = {
    "Midnight Neural": {
        "bg": "#080d19",
        "panel": "#10182a",
        "accent": "#8b7cff",
        "accent2": "#25c7e8",
    },
    "Cyber Blue": {
        "bg": "#06111d",
        "panel": "#0c1c2d",
        "accent": "#258bff",
        "accent2": "#21d4fd",
    },
    "Royal Purple": {
        "bg": "#10091e",
        "panel": "#1a1230",
        "accent": "#b56cff",
        "accent2": "#35c9ff",
    },
    "Aurora": {
        "bg": "#09151a",
        "panel": "#102329",
        "accent": "#35d6a5",
        "accent2": "#8b7cff",
    },
}

with st.sidebar:
    st.markdown("## 🧭 CareerPilot AI")
    st.caption("Multi-agent career intelligence")
    selected_theme = st.selectbox(
        "Interface theme",
        list(THEMES.keys()),
    )
    st.markdown("---")
    st.markdown("### AI architecture")
    st.markdown(
        """
        - 4 CrewAI specialists
        - Persistent CrewAI Memory
        - 3 custom tools
        - Live web research
        - BFS career graph
        """
    )
    st.markdown("---")
    st.caption(f"Model: {MODEL_ID}")
    st.caption("Keep API keys in Streamlit Secrets, never in GitHub.")

palette = THEMES[selected_theme]

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

    .stApp {{
        background:
          radial-gradient(circle at 12% 0%, {palette['accent']}28, transparent 32%),
          radial-gradient(circle at 95% 8%, {palette['accent2']}20, transparent 30%),
          {palette['bg']} !important;
        color: #eef2ff;
        font-family: 'DM Sans', sans-serif;
    }}

    h1,h2,h3 {{
        color: #f8fafc !important;
        font-family: 'Space Grotesk', sans-serif !important;
    }}

    [data-testid="stSidebar"] {{
        background: {palette['panel']} !important;
        border-right: 1px solid #293653;
    }}

    [data-testid="stSidebar"] * {{
        color: #e7edff;
    }}

    [data-testid="stWidgetLabel"] *,
    .stMarkdown p,
    .stMarkdown li {{
        color: #e7edff;
    }}

    /* White inputs with readable dark typed text */
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stChatInput"] textarea,
    [data-baseweb="input"] input,
    [data-baseweb="textarea"] textarea {{
        background: #ffffff !important;
        color: #111827 !important;
        -webkit-text-fill-color: #111827 !important;
        caret-color: #111827 !important;
        border: 1px solid #cbd5e1 !important;
        opacity: 1 !important;
    }}

    [data-testid="stTextInput"] input::placeholder,
    [data-testid="stTextArea"] textarea::placeholder,
    [data-testid="stChatInput"] textarea::placeholder {{
        color: #64748b !important;
        -webkit-text-fill-color: #64748b !important;
        opacity: 1 !important;
    }}

    [data-testid="stSelectbox"] [data-baseweb="select"] > div {{
        background: #ffffff !important;
        color: #111827 !important;
    }}

    [data-testid="stSelectbox"] [data-baseweb="select"] * {{
        color: #111827 !important;
        -webkit-text-fill-color: #111827 !important;
    }}

    .hero {{
        padding: 2rem;
        border: 1px solid {palette['accent']}88;
        border-radius: 22px;
        background: linear-gradient(
            120deg,
            {palette['accent']}35,
            {palette['accent2']}20
        );
        box-shadow: 0 18px 55px #0005;
        margin-bottom: 1.2rem;
    }}

    .eyebrow {{
        color: #a5b4fc !important;
        letter-spacing: .14em;
        font-size: .75rem;
        font-weight: 700;
    }}

    .muted {{
        color: #a8b3c7 !important;
    }}

    .panel {{
        border: 1px solid {palette['accent']}55;
        background: {palette['panel']}dd;
        padding: 1rem 1.1rem;
        border-radius: 16px;
        height: 100%;
        box-shadow: 0 12px 35px #0003;
    }}

    .metric {{
        padding: 1rem;
        border-radius: 15px;
        background: {palette['panel']};
        border: 1px solid {palette['accent']}55;
    }}

    div.stButton > button[kind="primary"],
    div.stFormSubmitButton > button {{
        background: linear-gradient(
            100deg,
            {palette['accent']},
            {palette['accent2']}
        ) !important;
        color: #ffffff !important;
        border: 0 !important;
        border-radius: 11px !important;
        font-weight: 700 !important;
        min-height: 2.8rem;
    }}

    a {{
        color: #9cc8ff !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# CAREER GRAPH AND BFS TOOL LOGIC
# ============================================================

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
    "database administrator", "it support specialist", "system administrator",
    "software architect", "ai researcher", "analytics engineer",
    "research analyst", "digital content designer",
}


def normalize_terms(text: str) -> List[str]:
    return [
        item.strip().lower()
        for item in re.split(r"[,;\n]+", text or "")
        if item.strip()
    ]


def infer_start_nodes(skills: str, interests: str) -> List[str]:
    candidates = normalize_terms(skills) + normalize_terms(interests)

    aliases = {
        "ai": "machine learning",
        "artificial intelligence": "machine learning",
        "ml": "machine learning",
        "data": "data analysis",
        "web": "web development",
        "cyber security": "cybersecurity",
        "network": "networking",
        "ui/ux": "ui ux design",
    }

    matched = []

    for term in candidates:
        mapped = aliases.get(term, term)

        if mapped in CAREER_GRAPH or mapped in CAREER_NODES:
            matched.append(mapped)
            continue

        for known in CAREER_GRAPH:
            if known in term and known not in matched:
                matched.append(known)

    return list(dict.fromkeys(matched))[:8]


def bfs_career_paths(
    start_nodes: List[str],
    max_depth: int = 4,
) -> List[Tuple[str, List[str]]]:

    queue = deque()
    visited_depth = {}
    discovered = []

    for node in start_nodes:
        if node in CAREER_GRAPH or node in CAREER_NODES:
            queue.append((node, [node], 0))
            visited_depth[node] = 0

    while queue:
        node, path, depth = queue.popleft()

        if node in CAREER_NODES and len(path) > 1:
            discovered.append((node, path))

        if depth >= max_depth:
            continue

        for neighbor in CAREER_GRAPH.get(node, []):
            next_depth = depth + 1

            if (
                neighbor not in visited_depth
                or next_depth < visited_depth[neighbor]
            ):
                visited_depth[neighbor] = next_depth
                queue.append(
                    (neighbor, path + [neighbor], next_depth)
                )

    shortest = {}

    for role, path in discovered:
        if role not in shortest or len(path) < len(shortest[role]):
            shortest[role] = path

    return sorted(
        shortest.items(),
        key=lambda item: (len(item[1]), item[0]),
    )[:10]


# ============================================================
# WEB SEARCH FUNCTIONS
# ============================================================

def duckduckgo_search(query: str, max_results: int = 5) -> List[dict]:
    try:
        with DDGS() as search_client:
            rows = list(
                search_client.text(
                    query,
                    max_results=max_results,
                )
            )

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
        return [{
            "title": "DuckDuckGo search unavailable",
            "url": "",
            "snippet": str(exc),
            "source": "DuckDuckGo",
        }]


def google_search(query: str, max_results: int = 5) -> List[dict]:
    if not GOOGLE_API_KEY or not GOOGLE_CSE_ID:
        return []

    try:
        response = requests.get(
            "https://www.googleapis.com/customsearch/v1",
            params={
                "key": GOOGLE_API_KEY,
                "cx": GOOGLE_CSE_ID,
                "q": query,
                "num": min(max_results, 10),
            },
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
        return [{
            "title": "Google search unavailable",
            "url": "",
            "snippet": str(exc),
            "source": "Google",
        }]


def search_all(query: str) -> List[dict]:
    results = duckduckgo_search(query, 5)
    results.extend(google_search(query, 5))

    unique = []
    seen = set()

    for item in results:
        url = item.get("url", "")
        key = url or item.get("title", "")

        if key and key not in seen:
            seen.add(key)
            unique.append(item)

    return unique[:10]


# ============================================================
# CREWAI TOOLS — THREE REAL CUSTOM TOOLS
# ============================================================

@tool("Career Web Research")
def career_web_search(query: str) -> str:
    """Search the web for current career roles, skill requirements,
    education pathways, beginner projects, and learning resources."""

    results = search_all(query)

    if not results:
        return "No web results were returned. Explain that research evidence is limited."

    return json.dumps(results, ensure_ascii=False, indent=2)


@tool("Career Skill Path Explorer")
def career_skill_path_explorer(skills: str, interests: str) -> str:
    """Explore the career skill graph using breadth-first search.
    Returns the shortest discovered routes from current skills to career roles."""

    starts = infer_start_nodes(skills, interests)
    paths = bfs_career_paths(starts)

    return json.dumps(
        {
            "recognized_start_nodes": starts,
            "career_paths": [
                {
                    "career": role,
                    "path": " -> ".join(path),
                }
                for role, path in paths
            ],
        },
        ensure_ascii=False,
        indent=2,
    )


@tool("Career Profile Analyzer")
def career_profile_analyzer(
    education: str,
    skills: str,
    interests: str,
    experience: str,
    career_goal: str,
) -> str:
    """Analyze a student's education, skills, interests, experience,
    and career goal to identify strengths and possible skill gaps."""

    starts = infer_start_nodes(skills, interests)
    paths = bfs_career_paths(starts)

    return json.dumps(
        {
            "education": education,
            "current_skills": skills,
            "interests": interests,
            "experience": experience,
            "goal": career_goal,
            "recognized_skills": starts,
            "possible_career_directions": [
                role for role, _ in paths[:8]
            ],
            "analysis_note": (
                "These are exploratory suggestions, not a guarantee "
                "of job eligibility or employment."
            ),
        },
        ensure_ascii=False,
        indent=2,
    )


# ============================================================
# CREWAI MEMORY
# ============================================================

@st.cache_resource(show_spinner=False)
def get_memory(groq_key: str):
    """Create the CrewAI Memory engine once per app process."""

    memory_llm = LLM(
        model=f"groq/{MODEL_ID}",
        api_key=groq_key,
        temperature=0.2,
    )

    return Memory(
        llm=memory_llm,
        embedder={"provider": "onnx"},
    )


def clean_profile_id(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "-", value.strip())
    return cleaned[:60] or "guest"


# ============================================================
# FOUR SPECIALIST AGENTS + FOUR TASKS
# ============================================================

def run_career_crew(
    profile: dict,
    groq_key: str,
    profile_id: str,
) -> dict:

    llm = LLM(
        model=f"groq/{MODEL_ID}",
        api_key=groq_key,
        temperature=0.3,
    )

    memory_engine = get_memory(groq_key)
    scoped_memory = memory_engine.scope(
        f"/careerpilot/{profile_id}"
    )

    memory_query = (
        f"Previous career guidance and decisions for this profile. "
        f"Current goal: {profile['career_goal']}. "
        f"Skills: {profile['skills']}."
    )

    try:
        recalled = scoped_memory.recall(memory_query)
        memory_context = str(recalled)[:7000] if recalled else (
            "No previous career memory was found for this profile."
        )
    except Exception as exc:
        memory_context = (
            "Memory recall was unavailable for this run: "
            + str(exc)[:500]
        )

    profile_json = json.dumps(profile, ensure_ascii=False, indent=2)

    # Agent 1 — Research Specialist
    research_agent = Agent(
        role="Career Research Specialist",
        goal=(
            "Research current career opportunities, role requirements, "
            "skills, education pathways, and beginner learning resources."
        ),
        backstory=(
            "You are a careful career researcher. You use web research "
            "tools and distinguish evidence from assumptions."
        ),
        llm=llm,
        tools=[career_web_search],
        memory=scoped_memory,
        allow_delegation=False,
        max_iter=5,
        verbose=False,
    )

    # Agent 2 — Career Analyst
    analyst_agent = Agent(
        role="Career Profile Analyst",
        goal=(
            "Match the user's education, skills, interests, and goals "
            "with realistic career directions."
        ),
        backstory=(
            "You are an experienced educational and career analyst. "
            "You explain why each suggested direction may fit."
        ),
        llm=llm,
        tools=[
            career_profile_analyzer,
            career_skill_path_explorer,
        ],
        memory=scoped_memory,
        allow_delegation=False,
        max_iter=5,
        verbose=False,
    )

    # Agent 3 — Roadmap Specialist
    roadmap_agent = Agent(
        role="Learning Roadmap Specialist",
        goal=(
            "Build a realistic learning roadmap with projects, "
            "skills, and measurable next steps."
        ),
        backstory=(
            "You design beginner-friendly learning plans that avoid "
            "unnecessary expensive courses and unrealistic promises."
        ),
        llm=llm,
        tools=[career_skill_path_explorer],
        memory=scoped_memory,
        allow_delegation=False,
        max_iter=4,
        verbose=False,
    )

    # Agent 4 — Quality Reviewer
    reviewer_agent = Agent(
        role="Career Report Quality Reviewer",
        goal=(
            "Review the final career report for accuracy, clarity, "
            "practicality, and unsupported claims."
        ),
        backstory=(
            "You are a strict editor. You remove invented facts, "
            "unverified statistics, unrealistic promises, and duplicate advice."
        ),
        llm=llm,
        memory=scoped_memory,
        allow_delegation=False,
        max_iter=3,
        verbose=False,
    )

    # Task 1 — Research
    research_task = Task(
        description=f"""
        Research career opportunities for this profile.

        PROFILE:
        {profile_json}

        PREVIOUS MEMORY:
        {memory_context}

        Use the Career Web Research tool for relevant searches.
        Research:
        - Suitable career roles
        - Common skills and education requirements
        - Beginner learning resources
        - Portfolio project ideas

        Use supplied search observations. Do not invent sources.
        """,
        expected_output=(
            "A structured research report with career roles, skill "
            "requirements, learning resources, and source URLs."
        ),
        agent=research_agent,
    )

    # Task 2 — Career analysis
    analysis_task = Task(
        description=f"""
        Analyze this profile using the research task output.

        PROFILE:
        {profile_json}

        Use the Career Profile Analyzer and Career Skill Path Explorer
        tools. Identify strengths, skill gaps, and up to three suitable
        career directions. Explain your reasoning and uncertainty.
        """,
        expected_output=(
            "A career-fit analysis with strengths, skill gaps, "
            "career options, and BFS skill pathways."
        ),
        agent=analyst_agent,
        context=[research_task],
    )

    # Task 3 — Roadmap
    roadmap_task = Task(
        description=f"""
        Create a practical beginner-friendly roadmap for this profile.

        PROFILE:
        {profile_json}

        Include:
        - A 30-day starter roadmap
        - Weekly learning goals
        - Three portfolio project ideas
        - Skills to practice
        - Ways to review progress

        Do not guarantee jobs, salaries, or admission outcomes.
        """,
        expected_output=(
            "A clear 30-day roadmap, weekly milestones, and "
            "three realistic beginner portfolio projects."
        ),
        agent=roadmap_agent,
        context=[research_task, analysis_task],
    )

    # Task 4 — Final review
    review_task = Task(
        description=f"""
        Review the research, analysis, and roadmap.

        PROFILE:
        {profile_json}

        Produce the final CareerPilot AI report with these headings:

        1. Profile Understanding
        2. Top Three Career Directions
        3. Existing Strengths
        4. Skills to Improve
        5. 30-Day Learning Roadmap
        6. Three Portfolio Projects
        7. Education Considerations
        8. What to Verify Next
        9. Research Sources

        Use only real URLs supplied by the research task.
        Clearly distinguish research observations from general advice.
        Keep the report practical, age-appropriate, and easy to understand.
        """,
        expected_output=(
            "A complete, reviewed CareerPilot report in Markdown."
        ),
        agent=reviewer_agent,
        context=[research_task, analysis_task, roadmap_task],
    )

    crew = Crew(
        agents=[
            research_agent,
            analyst_agent,
            roadmap_agent,
            reviewer_agent,
        ],
        tasks=[
            research_task,
            analysis_task,
            roadmap_task,
            review_task,
        ],
        process=Process.sequential,
        memory=False,
        verbose=False,
    )

    result = crew.kickoff()

    report = getattr(result, "raw", None) or str(result)

    # Save a concise summary to the same profile-specific memory.
    try:
        scoped_memory.remember(
            content=(
                "Career profile: "
                + profile_json
                + "\nCareer guidance summary: "
                + report[:9000]
            )
        )
        memory_saved = True
    except Exception:
        memory_saved = False

    return {
        "report": report,
        "memory_context": memory_context,
        "memory_saved": memory_saved,
    }


# ============================================================
# MAIN HERO — HTML IS EXPLICITLY ENABLED
# ============================================================

st.markdown(
    """
    <div class="hero">
        <div class="eyebrow">MULTI-AGENT AI • CAREER INTELLIGENCE</div>
        <h1 style="margin:.35rem 0 .25rem 0;">
            Find a direction. Build a path.
        </h1>
        <p class="muted" style="font-size:1.02rem;margin:0;">
            An intelligent career guidance system powered by
            CrewAI, persistent memory, research tools and Groq.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# STATUS CARDS
# ============================================================

status_data = [
    ("AI MODEL", "GPT-OSS-120B"),
    ("AGENTS", "4 SPECIALISTS"),
    ("MEMORY", "CREWAI MEMORY"),
    ("TOOLS", "3 CUSTOM TOOLS"),
]

columns = st.columns(4)

for col, (label, value) in zip(columns, status_data):
    with col:
        st.markdown(
            f"""
            <div class="metric">
                <div class="eyebrow">{label}</div>
                <div style="font-weight:700;color:#f8fafc;margin-top:.3rem;">
                    {value}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ============================================================
# PROFILE FORM
# ============================================================

col_a, col_b = st.columns([1.15, 0.85], gap="large")

with col_a:
    st.markdown("### Your Career Profile")

    with st.form("career_profile_form"):
        name = st.text_input(
            "Name (optional)",
            placeholder="How should we address you?",
        )

        profile_id = st.text_input(
            "Memory Profile ID",
            placeholder="e.g. my-career-profile-01",
            help=(
                "Use the same unique ID in future visits to retrieve "
                "your saved career memory. It is not a password."
            ),
        )

        education = st.text_input(
            "Education",
            placeholder="e.g. ICS, BS Computer Science",
        )

        skills = st.text_area(
            "Current Skills",
            placeholder="Python beginner, HTML, communication...",
            height=95,
        )

        interests = st.text_area(
            "Interests",
            placeholder="AI, cybersecurity, business, design...",
            height=85,
        )

        experience = st.selectbox(
            "Experience Level",
            [
                "Student / Beginner",
                "Some projects",
                "Internship / Work experience",
                "Experienced",
            ],
        )

        goal = st.text_input(
            "Career Goal",
            placeholder="AI Engineer, Data Analyst, or Explore options",
        )

        location = st.text_input(
            "Country or Region (optional)",
            placeholder="e.g. Pakistan",
        )

        submitted = st.form_submit_button(
            "🚀 Launch CareerPilot Agent Team",
            type="primary",
            use_container_width=True,
        )


# ============================================================
# AGENT TEAM PANEL — HTML RENDERING FIXED
# ============================================================

with col_b:
    st.markdown("### Your AI Agent Team")

    agent_panel = """
    <div class="panel">
        <p>
            <b>01 · Research Agent</b><br>
            <span class="muted">
                Researches current career opportunities and requirements.
            </span>
        </p>
        <p>
            <b>02 · Career Analyst</b><br>
            <span class="muted">
                Evaluates skills, education and interests.
            </span>
        </p>
        <p>
            <b>03 · Roadmap Agent</b><br>
            <span class="muted">
                Creates structured learning plans and projects.
            </span>
        </p>
        <p>
            <b>04 · Reviewer Agent</b><br>
            <span class="muted">
                Reviews and improves the final report.
            </span>
        </p>
        <p>
            <b>05 · Persistent Memory</b><br>
            <span class="muted">
                Retrieves and stores relevant career context.
            </span>
        </p>
    </div>
    """

    # IMPORTANT: This is the HTML rendering fix.
    st.markdown(agent_panel, unsafe_allow_html=True)

    st.info(
        "Enter your profile and launch the CrewAI team. "
        "You can use beginner-level skills."
    )


# ============================================================
# RUN THE MULTI-AGENT WORKFLOW
# ============================================================

if submitted:

    if not education.strip() or not skills.strip() or not interests.strip():
        st.warning(
            "Please enter your education, current skills, and interests."
        )
        st.stop()

    if not GROQ_API_KEY:
        st.error(
            "GROQ_API_KEY is missing. Add it in Streamlit Cloud "
            "→ Manage app → Settings → Secrets."
        )
        st.stop()

    # A profile ID is needed for memory retrieval between visits.
    # A temporary ID is used if the user leaves it blank.
    if profile_id.strip():
        selected_profile_id = clean_profile_id(profile_id)
    else:
        if "temporary_memory_id" not in st.session_state:
            st.session_state["temporary_memory_id"] = (
                "guest-" + uuid.uuid4().hex[:12]
            )
        selected_profile_id = st.session_state["temporary_memory_id"]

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
    st.markdown("## Agent Activity")

    activity = st.status(
        "Preparing the CrewAI team...",
        expanded=True,
    )

    try:
        activity.write("**Step 1:** Loading CrewAI Memory.")
        activity.write("**Step 2:** Creating four specialist agents.")
        activity.write("**Step 3:** Connecting three custom tools.")
        activity.write("**Step 4:** Running research, analysis and roadmap tasks.")

        result = run_career_crew(
            profile=profile,
            groq_key=GROQ_API_KEY,
            profile_id=selected_profile_id,
        )

        activity.write("**Step 5:** Reviewing the final career report.")

        activity.update(
            label="CareerPilot analysis completed",
            state="complete",
            expanded=False,
        )

        st.session_state["career_report"] = result["report"]
        st.session_state["career_profile"] = profile
        st.session_state["career_memory_saved"] = result["memory_saved"]
        st.session_state["career_memory_context"] = result["memory_context"]
        st.session_state["career_profile_id"] = selected_profile_id

    except Exception as exc:
        activity.update(
            label="Agent workflow failed",
            state="error",
            expanded=True,
        )
        st.error(f"CrewAI error: {exc}")
        st.caption(
            "Check the Groq API key, installed packages, "
            "CrewAI compatibility, and Streamlit logs."
        )


# ============================================================
# DISPLAY THE FINAL REPORT
# ============================================================

if "career_report" in st.session_state:

    st.markdown("---")
    st.markdown("## Your Career Guidance Report")

    st.markdown(st.session_state["career_report"])

    st.download_button(
        "⬇️ Download Career Report",
        data=st.session_state["career_report"],
        file_name="careerpilot_report.md",
        mime="text/markdown",
    )

    with st.expander("Memory and Agent Details"):
        st.write(
            "Memory Profile ID:",
            st.session_state.get("career_profile_id", "Temporary"),
        )

        if st.session_state.get("career_memory_saved"):
            st.success("Career context was saved through CrewAI Memory.")
        else:
            st.warning(
                "The report completed, but the memory save could not "
                "be confirmed. Check the application logs."
            )

        st.caption(
            "The temporary guest profile ID is not intended for "
            "retrieval in a future browser session."
        )

        previous_memory = st.session_state.get(
            "career_memory_context",
            "",
        )

        if previous_memory:
            st.markdown("**Previously recalled context**")
            st.write(previous_memory[:3000])


# ============================================================
# FOOTER
# ============================================================

st.markdown("---")

st.caption(
    "CareerPilot AI • Streamlit • CrewAI • Groq GPT-OSS-120B "
    "• DuckDuckGo • BFS • Persistent Memory"
)
