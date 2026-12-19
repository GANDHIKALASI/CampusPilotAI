# Contributing to CampusPilot AI

Thanks for your interest in CampusPilot AI — a syllabus-grounded academic RAG copilot (FastAPI backend, Next.js frontend, Supabase pgvector, Google Gemini).

## Setup

Follow the Local Setup section in the README. Prerequisites: Python 3.11, Node 20+, Git, plus a Supabase project (pgvector enabled) and a Gemini API key.

## Run the offline tests

From the repository root:

    PYTHONPATH=backend backend/.venv/bin/python backend/tests/test_rag_orchestrator_suite.py
    PYTHONPATH=backend backend/.venv/bin/python backend/tests/test_rag_enhancements_suite.py

On Windows, use `backend\.venv\Scripts\python` instead.

## Before you open a pull request

- Keep each PR small and focused on one change.
- Run the offline tests above and note the result in your PR description.
- For frontend changes, run `npm run lint` and `npm run build` in `frontend/`.
- Never commit a real `.env` file or API keys. Use the `.env.example` files as templates.
- If AI tools helped you write code or docs, say so in the PR description and make sure you verified the result yourself (ran it, read the output).

## Reporting bugs

Open an issue with: what you ran, what you expected, what happened, and the exact error text. Screenshots help for UI issues.
