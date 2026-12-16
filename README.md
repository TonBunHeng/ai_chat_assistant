# AngkorVers AI - Tourism Information Service (Cambodia)

An intelligent AI Tourism Information Service specialized in Cambodia tourism built with **FastAPI**, **RAG (Retrieval-Augmented Generation)**, **Anthropic Claude (`claude-sonnet-5-5`)**, **SQLite**, and **Vue 3 + Vite**.

---

## AI Model Details

- **AI Model**: Claude Sonnet 5.5 (`claude-sonnet-5-5`) by default, via the Anthropic API; configurable with `CLAUDE_MODEL`
- **Embedding & Semantic Matching**: RapidFuzz fuzzy scoring and high-dimensional semantic vector search over Cambodia tourism datasets
- **Architecture**: Claude answers, grounded in verified Cambodia tourism data

---

## Chatbot Operating Modes & Capabilities

### 1. AI Engine
Every answer comes from **Anthropic Claude** (`claude-sonnet-5-5` by default), combined with live tools (weather, currency, events, OpenStreetMap places) and the verified tourism dataset.

### 2. Language Modes
- **Khmer Mode (ភាសាខ្មែរ)**: Automatic detection of Khmer script with strict 100% Khmer responses (no mixed English prose).
- **English Mode**: International mode tailored for foreign tourists and visitors.

### 3. Functional & Tool Modes (Intents)
- **Interactive Itinerary Planning**: Generates structured 1-to-5+ day travel schedules with cost/budget breakdown and interactive day tabs.
- **Weather Advisory Mode**: Provides real-time weather forecasts and seasonal packing recommendations.
- **Currency Conversion Mode**: Real-time / cached USD $\leftrightarrow$ KHR (Cambodian Riel) conversion with quick denomination chips.
- **Smart Recommendation Mode**: Ranks temples, beaches, food, and attractions based on user interest & budget.
- **Events & Cultural Festivals Mode**: Information on Cambodian holidays (Khmer New Year, Water Festival, Pchum Ben, etc.).
- **AI Grounded Sources**: Direct verification cards for matched places with Google Maps links.
- **Suggested Topics**: Smart 2x2 topic recommendation cards with instant follow-up prompts.

### 4. UI Modes
- **Light Theme**
- **Dark Theme**

---

## Software & Package Requirements

### System Prerequisites
- **Node.js**: v20.19 or v22.12+ (required by Vite 8)
- **Python**: v3.9.0 or higher
- **Anthropic API key**: create one in the [Claude Console](https://platform.claude.com/settings/keys) (the account needs credit)

### Key Python Packages (`backend/requirements.txt`)
- `fastapi` & `uvicorn[standard]` (REST API Web Framework)
- `pydantic` & `pydantic-settings` (Data Validation & Environment Management)
- `python-dotenv` (Environment Variables)
- `anthropic` (official Claude SDK) & `requests` (weather, currency and places APIs)
- `rapidfuzz` & `numpy` (RAG Vector Search & Semantic Similarity)
- `pytest` & `httpx` (Automated Test Suite)

### Key Frontend Packages (`frontend/package.json`)
- `vue` & `vue-router` (Frontend UI Framework & Routing)
- `vite` 8 (Frontend Build Tool & Dev Server)
- `axios` (HTTP API Client)
- `lucide-vue-next` (Modern Lucide Icons for Vue 3)
- `tailwindcss` (Utility-first CSS framework)

---

## How to Run the Project

### Step 1: Configure Environment Variables

Copy the example file and add your Anthropic API key:

```bash
cp backend/.env.example backend/.env
```

```env
ANTHROPIC_API_KEY=your_anthropic_api_key_here
# Optional: leave empty for the default (claude-sonnet-5-5).
# claude-opus-5-5 is the most capable (costs more); claude-haiku-5-5 is cheapest and fastest.
CLAUDE_MODEL=
CLAUDE_EFFORT=medium
```

If Claude declines a request, the API automatically retries it on a fallback model (server-side fallback). If Claude can't be reached, the chat shows a short error message.

For a Vercel deployment, set `ANTHROPIC_API_KEY` (and optionally `CLAUDE_MODEL`) in the backend project's environment variables.

---

### Step 2: Run Backend Server (FastAPI)

Open **Terminal 1**:

```bash
# Navigate to backend directory
cd backend

# Create & activate virtual environment (macOS / Linux)
python3 -m venv venv
source venv/bin/activate

# Install Python requirements
pip install -r requirements.txt

# Start backend server
python3 run.py
```

- **Backend API**: `http://localhost:8000`
- **Swagger Documentation**: `http://localhost:8000/docs`
- **Health Check**: `http://localhost:8000/api/health`

---

### Step 3: Run Frontend Web Application (Vue 3)

Open **Terminal 2**:

```bash
# Navigate to frontend directory
cd frontend

# Install Node dependencies
npm install

# Start Vite dev server
npm run dev
```

---

### Run the Tests

From the project root, with the backend virtual environment active:

```bash
python -m pytest
```

---

## Sample Test Questions

### Khmer Questions
1. `"អង្គរវត្តនៅឯណា?"`
2. `"តើទៅសៀមរាបគួរទៅកន្លែងណាខ្លះ?"`
3. `"រៀបចំដំណើរកំសាន្តសៀមរាប 3 ថ្ងៃឲ្យខ្ញុំ"`
4. `"តើម្ហូបអាហារល្បីៗនៅកម្ពុជាមានអ្វីខ្លះ?"`
5. `"ខ្ញុំចូលចិត្តឆ្នេរសមុទ្រ តើគួរទៅកោះណា?"`

### English Questions
1. `"Where is Angkor Wat located?"`
2. `"What are the top things to do in Siem Reap?"`
3. `"Can you create a 3-day travel itinerary for Siem Reap?"`
4. `"What traditional Cambodian food should I try?"`
5. `"What is the best time of year to visit Kampot and Bokor Mountain?"`
