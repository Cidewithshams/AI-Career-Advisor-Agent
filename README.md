# CareerPilot AI — Career Advisor Agent

A single-agent career guidance application built with **Streamlit**, **Groq GPT-OSS-120B**, **DuckDuckGo search**, optional **Google Custom Search**, and a **Breadth-First Search (BFS)** career graph.

## Features

- Collects education, current skills, interests, experience level, career goal, and region.
- Plans career research queries.
- Uses DuckDuckGo search by default.
- Supports optional Google Programmable Search for users who already have API access.
- Uses BFS to explore shortest paths through a small skill-to-career graph.
- Uses GPT-OSS-120B to synthesize profile information and research observations.
- Displays sources and allows downloading the report.

## Architecture

`User Profile → Agent Planner → Search Tools → BFS Career Graph → Groq LLM → Career Report`

This is a **single-agent orchestration workflow**. The Python application controls the plan/tool/observation cycle; the LLM creates the final career guidance from the collected evidence.

### Why BFS?

BFS is applied to a predefined graph of skills and career roles. It explores the graph level by level and finds short paths such as:

`Python → Machine Learning → AI Engineer`

BFS is not used as a web-search algorithm. The search engines retrieve web pages; BFS explores the career graph.

## 1. Run locally

Use Python 3.10 or newer.

```bash
git clone YOUR_REPOSITORY_URL
cd YOUR_REPOSITORY_FOLDER

python -m venv .venv
```

Activate the environment:

**Windows**
```bash
.venv\Scripts\activate
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Set your Groq API key as an environment variable:

**Windows PowerShell**
```powershell
$env:GROQ_API_KEY="your_groq_api_key"
```

**macOS / Linux**
```bash
export GROQ_API_KEY="your_groq_api_key"
```

Run:

```bash
streamlit run app.py
```

## 2. Deploy on Streamlit Community Cloud

1. Push `app.py`, `requirements.txt`, and `README.md` to a GitHub repository.
2. Open https://share.streamlit.io/
3. Select **New app** and choose your repository.
4. Set the main file path to `app.py`.
5. Deploy the app.
6. Open the app's **Settings → Secrets** and add:

```toml
GROQ_API_KEY = "your_groq_api_key"
```

Never put API keys directly in `app.py` or commit them to GitHub.

## 3. Optional Google Search

DuckDuckGo works without a Google API key. Google Custom Search is optional and only works if you already have access to the Google Custom Search JSON API and a Programmable Search Engine ID.

Add these values to Streamlit Secrets:

```toml
GROQ_API_KEY = "your_groq_api_key"
GOOGLE_API_KEY = "your_google_api_key"
GOOGLE_CSE_ID = "your_programmable_search_engine_id"
```

**Important:** Google's documentation currently says the Custom Search JSON API is closed to new customers and existing customers must transition by January 1, 2027. Therefore Google search is optional; DuckDuckGo remains the default search provider.

## 4. Model

The configured Groq model ID is:

```text
openai/gpt-oss-120b
```

## 5. Project files

```text
CareerPilot-AI/
├── app.py
├── requirements.txt
└── README.md
```

## Notes and limitations

- Search results can be incomplete or temporarily unavailable. Verify important details using official university, certification, and employer websites.
- The BFS career graph is intentionally small and educational. Expand `CAREER_GRAPH` in `app.py` to add more skills and career roles.
- Career recommendations are informational, not guarantees of employment, admission, or salary.
- Do not commit `.streamlit/secrets.toml` to GitHub.
