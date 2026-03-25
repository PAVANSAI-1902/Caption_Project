# Caption_Project

A production-oriented AI career coaching application that analyzes skill gaps, builds realistic action plans, and gives practical next-step guidance for target job roles.

## Why This Project

Job seekers usually get generic advice. AI Career Copilot focuses on context-aware, execution-first coaching based on:

- Current skills
- Completed skills
- Target role
- Timeline constraints
- Ongoing conversation context

## Core Features

- Intelligent skill gap analysis by category and priority
- Adaptive roadmap generation that avoids repeating completed skills
- Single actionable next step designed for 1-2 hours of focused work
- Project suggestions aligned to hiring signals
- Reality-check mode with direct, practical feedback
- Follow-up question mode with persistent conversation memory
- Session telemetry and export tools (JSON and Markdown)

## Tech Stack

- Python 3.11+
- Streamlit (frontend)
- Requests (NVIDIA API integration)
- Python Dotenv (environment configuration)

## Project Structure

```text
AI_career_copilot/
  AI_career_copilot_backend/
    __init__.py
    config.py
    prompts.py
    service.py
    types.py
  AI_career_copilot_streamlit/
    app.py
  .env
  .gitignore
  requirements.txt
  test.py
```

## Quick Start

### 1) Clone and enter project

```bash
git clone <your-repo-url>
cd AI_career_copilot
```

### 2) Create and activate virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
```

macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3) Install dependencies

```bash
pip install -r requirements.txt
```

### 4) Configure environment

Create a `.env` file at project root:

```env
NVIDIA_API_KEY=your_nvidia_api_key
NVIDIA_MODEL=meta/llama-4-maverick-17b-128e-instruct
NVIDIA_FALLBACK_MODELS=meta/llama-3.3-70b-instruct
NVIDIA_INVOKE_URL=https://integrate.api.nvidia.com/v1/chat/completions
NVIDIA_TEMPERATURE=0.35
NVIDIA_TOP_P=0.9
NVIDIA_MAX_TOKENS=1800
NVIDIA_RETRY_ATTEMPTS=2
REQUEST_TIMEOUT_SECONDS=60
MAX_HISTORY_ITEMS=20
```

### 5) Run the app

```bash
streamlit run AI_career_copilot_streamlit/app.py
```

Open the local URL shown in your terminal (typically http://localhost:8501).

## API Smoke Test

Run a one-call provider check:

```bash
python test.py
```

Expected result:

- HTTP status 200
- Response containing `API_OK`

## Usage Flow

1. Enter current skills and target role
2. Mark completed skills and set timeline
3. Run Analyze Skill Gap
4. Run Get Next Step for immediate action
5. Ask follow-up questions to refine strategy over time

## Production Notes

- Keep secrets only in `.env` and never commit API keys
- Rotate API keys if accidentally exposed
- Use fallback models to increase resiliency
- Treat exported session files as potentially sensitive career data

## Troubleshooting

- `Missing NVIDIA_API_KEY`: verify `.env` is present in project root
- HTTP 401/403: invalid or unauthorized NVIDIA key
- HTTP 404: model unavailable for your account or endpoint
- HTTP 429: rate/quota exceeded, retry later or increase quota

## Contributing

Contributions are welcome.

Suggested workflow:

1. Create a feature branch
2. Keep changes focused and small
3. Run local checks before PR
4. Open a PR with clear summary and test steps

## Roadmap

- Add role presets and domain templates
- Add optional persistence layer for user sessions
- Add automated tests for backend service logic
- Add CI for lint and syntax validation

## License

No license file is included yet. Add a project license before public distribution.

## Acknowledgments

README structure inspired by open-source README best practices emphasizing:

- Strong first impression
- Clear quick start
- Practical feature highlights
- Solid project hygiene
