# BHOJAN — Intelligent Food. Smarter Living.
### Powered by **AMMU** (Your Personal Kitchen Companion)

**BHOJAN** (derived from the Sanskrit/Hindi word *भोजन*, meaning food or a meal) is a full-stack **Intelligent Kitchen Operating System** built for Indian households. Instead of acting like a static recipe website, BHOJAN continuously maintains a **Household Digital Kitchen Twin** and runs an explainable **Kitchen Decision Engine** over your real pantry inventory, expiry dates, INR budget, cooking time, nutrition goals, and family allergies.

---

## Key Features

1. **Household Digital Kitchen Twin**: Tracks real-time pantry inventory, purchase & expiry dates, consumption history, household members, dietary restrictions, allergens, and ₹ INR budgets.
2. **Explainable Kitchen Decision Engine**:
   - Evaluates available vs missing ingredient quantities with Indian unit conversions (`g`, `kg`, `ml`, `l`, `pcs`, `cup`, `tbsp`, `tsp`).
   - Calculates missing ingredient costs in **INR (₹)** deterministically.
   - **Hard-blocks** recipes that violate any household member's declared allergy (expanding regional aliases like *moongphali/palli/groundnut* for peanut, *paneer/curd/ghee* for dairy, *atta/rava/suji* for gluten).
   - Scores and explains recommendations transparently across pantry coverage, expiry rescue, budget fit, time fit, nutrition alignment, and regional preference.
3. **AMMU — Grounded Conversational Kitchen Assistant**: Answers everyday questions (*"What can I cook today?"*, *"Which ingredients expire soon?"*, *"Can I make dinner under ₹100?"*) by retrieving real household Kitchen Twin data first. Uses configurable LLM APIs (`openai`, `gemini`, `openai_compatible`) or activates a transparent deterministic fallback when no API key is configured.
4. **Smart Pantry**: Full CRUD, search/filtering, low-stock & expiry alerts, consumption & discard logging, full transaction history, and strict separation of **actual recorded expiry dates** from **estimated freshness scores**.
5. **Food Waste Prevention Engine**: Prioritizes expiring items, matches them to safe rescue recipes, tracks discard losses in ₹, detects unused items, and gives purchasing habit insights.
6. **Family Food Intelligence**: Household profiles with per-member diet types, spice tolerance, dietary restrictions, and allergen enforcement.
7. **Smart Grocery Optimizer**: Auto-generates deduplicated shopping lists from meal plans and low-stock pantry thresholds, subtracts existing pantry stock, estimates INR costs, and auto-restocks the pantry when marked purchased.
8. **Nutrition Intelligence**: Per-serving, whole-recipe, serving-size scaling, ingredient-level breakdowns, and daily meal summaries with IFCT / ICMR-NIN reference disclaimers (non-medical).
9. **Recipe Intelligence & Indian Culinary Knowledge**: Curated dataset covering **Telangana, Andhra Pradesh, Tamil Nadu, Karnataka, Kerala, Maharashtra, and North Indian** cuisines, plus manual entry, raw recipe text parsing, and honest JSON-LD URL importing.
10. **Intelligent Cooking Copilot**: Step-by-step guided cooking with live timers, substitution suggestions, and troubleshooting Q&A.
11. **Kitchen Analytics**: Real-time charts & KPIs distinguishing tracked records from clearly labeled estimates.

---

## Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Modern Responsive CSS, React Router, Lucide Icons
- **Backend**: Python 3.10+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PyJWT, bcrypt, httpx, BeautifulSoup4
- **Database**: PostgreSQL 16 with `pgvector` via Docker Compose
- **Testing**: Pytest (backend integration & unit tests), TypeScript + Vite production build

---

## Folder Structure

```text
BHOJAN/
├── backend/
│   ├── alembic/                 # Database migrations (0001_initial_schema.py)
│   ├── app/
│   │   ├── api/routes/          # 13 REST API modules
│   │   ├── core/                # Config, SQLAlchemy engine, JWT security, deps
│   │   ├── models/              # 21 normalized PostgreSQL tables
│   │   ├── schemas/             # Pydantic request/response contracts
│   │   └── services/            # Decision Engine, Twin, AMMU, Nutrition, Waste, Seed
│   ├── tests/                   # Pytest unit & integration suites
│   ├── .env.example
│   ├── alembic.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/                 # Typed fetch wrapper with JWT & household scoping
│   │   ├── components/          # BHOJAN SVG emblem, AMMU avatar, AppLayout
│   │   ├── context/             # AuthContext & household switcher
│   │   ├── pages/               # All 17 application screens
│   │   └── styles/              # Deep forest green, warm ivory, sage & terracotta theme
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts
├── docs/ARCHITECTURE.md
├── knowledge_base/indian_culinary_knowledge.json
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## Setup & Execution on Windows (VS Code PowerShell)

Environment files contain local configuration and are intentionally excluded from Git. Before running the app, create your own local files by copying the example files below. Do not commit `.env` files or put real credentials in the examples.

### Prerequisites
- **Docker Desktop** (for PostgreSQL + `pgvector` — no manual `psql` installation needed)
- **Python 3.10+**
- **Node.js 18+**

### 1. Start PostgreSQL via Docker Compose
Open the extracted `BHOJAN` folder in VS Code and run in a PowerShell terminal:
```powershell
Copy-Item .env.example .env
Copy-Item backend\.env.example backend\.env
docker compose up -d
```
*(Note: Docker Compose maps PostgreSQL to host port `5433` by default so it won't conflict with any local PostgreSQL on port `5432`.)*

### 2. Configure & Run Backend (FastAPI + Alembic)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
- Interactive API docs (Swagger UI): `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

### 3. Configure & Run Frontend (React + Vite)
Open a second PowerShell terminal in VS Code:
```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### 4. Optional AI (LLM) Configuration
In `backend/.env`, leave `LLM_PROVIDER=none` to run with the **grounded deterministic fallback**, or enable an external provider:
```env
LLM_PROVIDER=gemini   # or openai / openai_compatible
LLM_API_KEY=your-real-api-key
LLM_MODEL=gemini-2.0-flash
```
BHOJAN never fabricates AI responses: API payloads and the UI badge explicitly show whether an answer came from an LLM or the deterministic Kitchen Twin fallback.

### 5. Running Automated Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```
And to verify the frontend TypeScript & Vite production build:
```powershell
cd frontend
npm run build
```

---

## Known Limitations & Transparency Notes

1. **Docker Desktop Requirement**: The default `DATABASE_URL` assumes Docker Desktop is running `docker compose up -d` on port `5433`. If using a local PostgreSQL installation instead, update `DATABASE_URL` in `backend/.env`.
2. **External Grocery Prices**: Estimated costs in **₹ INR** come from BHOJAN's curated Indian ingredient reference catalog rather than live supermarket APIs.
3. **Nutritional Estimates**: Nutrition values are culinary estimates derived from IFCT / ICMR-NIN reference tables and standard edible-portion weights; BHOJAN is not a medical diagnostic tool.
4. **URL Recipe Importing**: Sites that block automated HTTP requests (HTTP 401/403/429) or omit JSON-LD `Recipe` schema will return a transparent error guiding you to use **Paste Recipe Text**.
