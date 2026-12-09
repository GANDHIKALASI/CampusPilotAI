<div align="center">

  <img src="frontend/public/logo.jpg" alt="CampusPilot AI Logo" width="112" style="border-radius: 22px; box-shadow: 0 10px 30px rgba(0,0,0,0.25);" />

  # CampusPilot AI

  **Syllabus-Grounded Academic RAG Copilot for University Engineering Students**

  <p>
    Eliminating AI hallucinations in technical education through vector-grounded retrieval, clickable page-level citations, and empirically calibrated negative rejection.
  </p>

  <p>
    <a href="https://campuspilotai.vercel.app"><strong>Live Application »</strong></a> •
    <a href="https://github.com/GANDHIKALASI/CampusPilotAI"><strong>Repository »</strong></a> •
    <a href="#-evaluations--benchmarks"><strong>Evaluations</strong></a> •
    <a href="#-architecture"><strong>Architecture</strong></a> •
    <a href="#-local-setup"><strong>Setup</strong></a>
  </p>

  <p>
    <a href="https://campuspilotai.vercel.app"><img src="https://img.shields.io/badge/Live-campuspilotai.vercel.app-000000?style=for-the-badge&logo=vercel&logoColor=white" alt="Live Demo" /></a>
    <img src="https://img.shields.io/badge/Frontend-Next.js_16_%7C_React_19-000000?style=for-the-badge&logo=nextdotjs&logoColor=white" alt="Next.js 16" />
    <img src="https://img.shields.io/badge/Backend-FastAPI_%7C_Python_3.11-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
    <img src="https://img.shields.io/badge/Vector_DB-Supabase_pgvector-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white" alt="Supabase pgvector" />
    <img src="https://img.shields.io/badge/Inference-Google_Gemini-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Google Gemini" />
    <img src="https://img.shields.io/badge/Negative_Rejection-100%25-10B981?style=for-the-badge&logo=shield" alt="100% Negative Rejection" />
  </p>

</div>

---

## 📌 Overview

Generic LLMs frequently fabricate formulas, invent textbook sections, or drift outside a university syllabus. **CampusPilot AI** anchors every academic response in verified course PDFs and pre-mapped curricula, returning structured answers with **clickable page-level citations (`[S1]`, `[S2]`)** and **100% rejection on out-of-syllabus queries**.

### Key Engineering Highlights
- **Hybrid Lexical–Semantic RAG:** Combines `768`-d MRL `gemini-embedding-2` cosine search (`pgvector` HNSW) with lexical term-overlap reranking for exact CS acronyms (`CIDR`, `TLB`, `ACID`).
- **Multi-Turn Query Contextualization:** Enriches referential follow-up questions (*"Explain its time complexity"*) for vector search while keeping stored conversation history clean.
- **Anti-Fabrication Citation Guard:** Regex-validates every `[S1]`/`[S2]` tag emitted by the LLM against retrieved chunk IDs, rejecting hallucinated references.
- **Intra-Page Token Chunking:** `PyMuPDF` + `tiktoken` (`500` tokens, `75` overlap) with PDF ligature normalization (`ﬁ`→`fi`, `ﬂ`→`fl`) and strict single-page boundaries for accurate page citations.
- **Multi-Tenant Security & Idempotency:** Supabase Row-Level Security (RLS) isolates private student PDFs from shared curricula, paired with atomic credit accounting and heartbeat-leased idempotency keys.

---

## 📊 Evaluations & Benchmarks

CampusPilot AI is quantitatively benchmarked across retrieval quality, end-to-end latency, cost efficiency, security isolation, and automated unit tests ([retrieval_evaluation_results.json](retrieval_evaluation_results.json), [rag_e2e_evaluation_report.json](backend/tests/rag_e2e_evaluation_report.json)).

### 1. Threshold Calibration (`20` Questions • `7` Query Categories • `5` CS Subjects)

| Cosine Threshold | Precision@5 | Recall@5 | Hit Rate@5 | MRR | Negative Rejection | Verdict |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `0.40` – `0.50` | `0.1647` | `0.7647` | `0.8235` | `0.7549` | `0.0%` | Leaks out-of-syllabus noise |
| `0.55` | `0.1647` | `0.7647` | `0.8235` | `0.7157` | `0.0%` | Fails negative rejection |
| **`0.60` (Production)** | **`0.1647`** | **`0.7647`** | **`0.8235`** | **`0.7010`** | **`100.0%`** | **Optimal balance** |
| `0.65` | `0.1990` | `0.7647` | `0.8235` | `0.3971` | `100.0%` | MRR drops sharply |
| `0.70` | `0.2490` | `0.7647` | `0.8235` | `0.2696` | `100.0%` | Over-constrains ranking |

### 2. Performance, Cost & Reliability Metrics

| Dimension | Measured Result | Source |
| :--- | :--- | :--- |
| **End-to-End RAG Latency** | **`1,992.3 ms`** (`609.2 ms` embed + `533.1 ms` pgvector + `850.0 ms` Gemini) | `rag_e2e_evaluation_report.json` |
| **Estimated Cost / Turn** | **`$0.000123 USD`** | `rag_e2e_evaluation_report.json` |
| **Exact & Conceptual Hit Rate** | **`100%`** Hit Rate (`1.0` MRR exact, `0.78` MRR conceptual) | `retrieval_evaluation_results.json` |
| **Unanswerable Query Rejection** | **`100%`** (`0` false positives at threshold `0.60`) | `retrieval_evaluation_results.json` |
| **Security & Credit Safety** | **`PASS`** (RLS isolation, JWT tamper resistance, ACID zero-loss credits) | `rag_e2e_evaluation_report.json` |
| **Offline Unit Test Suites** | **`21 / 21 PASS`** (`12` RAG orchestrator + `9` RAG/cleaning/stream tests) | `backend/tests/` |

---

## 🏛️ Architecture

Decoupled client–server deployment with internal Docker port isolation, TLS edge termination, and managed vector persistence.

```mermaid
flowchart LR
    User["Student Browser"] -->|HTTPS| Vercel["Vercel Edge<br/>Next.js 16 • React 19"]
    Vercel -->|REST + JWT| Proxy["AWS EC2 • Nginx<br/>Reverse Proxy (80/443)"]
    Proxy -->|Internal Bridge :8000| API["FastAPI Backend<br/>RAG + Hybrid Reranker"]
    API -->|768-d Embeddings & LLM| Gemini["Google Gemini<br/>gemini-embedding-2 • Flash"]
    API -->|pgvector HNSW + RLS| Supabase["Supabase PostgreSQL 15<br/>Auth • Storage • RPC"]
```

### RAG Query Lifecycle

```mermaid
sequenceDiagram
    autonumber
    actor S as Student
    participant API as FastAPI RAG
    participant G as Google Gemini
    participant DB as Supabase pgvector

    S->>API: Ask question (with optional turn history)
    API->>API: Contextualize follow-up query for retrieval
    API->>G: Embed query (RETRIEVAL_QUERY, 768-d)
    G-->>API: Query vector
    API->>DB: Cosine search (threshold ≥ 0.60, RLS scoped)
    DB-->>API: Top-k chunks + metadata
    alt No chunks ≥ 0.60
        API-->>S: Explicit out-of-syllabus notice + safe general fallback
    else Chunks retrieved
        API->>API: Deduplicate overlaps & hybrid lexical-semantic rerank
        API->>G: Grounded prompt with [S1], [S2] source contract
        G-->>API: Answer with inline citations
        API->>API: Validate citation IDs against source_lookup
        API-->>S: Response + clickable citation cards
    end
```

---

## 💻 Tech Stack & Status

| Layer | Stack | Status |
| :--- | :--- | :--- |
| **Frontend** | Next.js 16 (App Router), React 19, TypeScript 5, Tailwind CSS v4 | Deployed on Vercel |
| **Backend** | Python 3.11, FastAPI, Uvicorn, PyMuPDF, Tiktoken, Asyncpg | Containerized (Docker + Nginx) |
| **AI & Vector DB** | Google Gemini (`gemini-3.5-flash-lite` fallback chain, `gemini-embedding-2`), Supabase `pgvector` (HNSW) | Verified & benchmarked |
| **Curriculum & Vault** | BCA Sem V & VI seeded (SE, AI, Data Science, Java, Algorithms) + private PDF uploads | Active with RLS |
| **Billing** | Razorpay order & webhook routes | Staged (deferred for pilot) |

---

## 🛠️ Local Setup

```bash
# 1. Clone
git clone https://github.com/GANDHIKALASI/CampusPilotAI.git
cd CampusPilotAI

# 2. Backend (http://localhost:8000/docs)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Add SUPABASE_URL, SUPABASE_SECRET_KEY, GEMINI_API_KEY
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 3. Frontend (http://localhost:3000)
cd ../frontend
npm install
cp .env.example .env.local   # Set NEXT_PUBLIC_API_URL=http://localhost:8000/api + Supabase keys
npm run dev
```

Run offline backend verification tests:
```bash
PYTHONPATH=backend .venv/bin/python backend/tests/test_rag_orchestrator_suite.py
PYTHONPATH=backend .venv/bin/python backend/tests/test_rag_enhancements_suite.py
```

---

<div align="center">

  **Built by [Gandhi Kalasi](https://github.com/GANDHIKALASI)** · Full-Stack & AI Systems Developer

  <a href="https://github.com/GANDHIKALASI"><img src="https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub" /></a>
  <a href="https://www.linkedin.com/in/gandhi-kalasi/"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn" /></a>
  <a href="https://www.instagram.com/bug_gandhi/"><img src="https://img.shields.io/badge/Instagram-E4405F?style=flat-square&logo=instagram&logoColor=white" alt="Instagram" /></a>
  <a href="https://portfolio-one-dun-f2390maeuj.vercel.app/"><img src="https://img.shields.io/badge/Portfolio-000000?style=flat-square&logo=vercel&logoColor=white" alt="Portfolio" /></a>
  <a href="mailto:ffgandhi09@gmail.com"><img src="https://img.shields.io/badge/Email-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email" /></a>

</div>
