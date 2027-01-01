# Eco-Sync — synthetic campus barter prototype

This repository is **Eco-Sync**, a two-way and three-way category-based circular exchange demonstration. It is not FinSight or a verified financial product. Previously listed live/demo URLs have not been validated against this repository and should not be treated as a current deployment.

## What is safe to demonstrate

- Explicitly consent to the synthetic demo; the server generates a fictional participant alias and an ephemeral session capability. No real names, email addresses, passwords or hostel details are requested.
- List a fictional item by manually confirming its category and reported condition. A locally generated geometric image fixture can be validated in memory with explicit consent. The vision provider is disabled: result is unknown, confidence is null, and no item is created from an image or filename. Images are not published or sent to any AI provider.
- Create two reciprocal category intents or a three-party cycle. Candidate matching is exact-category rule-based, not a calibrated similarity or AI confidence score. Items are transactionally reserved and inaccessible to another pending match. Each participant can view and independently accept the same reservation; the final consent records demo points once.
- Text-only lost and found is synthetic. No actual contact, notification, account service, physical exchange or measured environmental impact is claimed.
- Session capabilities are scoped and expire; the isolated demo SQLite store is disposable and does not connect to legacy data or cloud accounts. Reloading the browser may lose its in-memory tokens; server restart clears participants and state. It is a local single-process prototype, not production authentication or a serverless persistence design.

## Run locally (no Gemini key or real data needed)

From the repository root:

    python -m venv .venv
    # Activate your environment using your shell's command.
    python -m pip install -r requirements.txt -r requirements-dev.txt
    PYTHONPATH=backend python -m pytest backend/test_business_flow.py backend/test_gemini_integration.py backend/test_frontend_contract.py -q
    node --check frontend/app.js
    cd backend
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

In another terminal from the repo root:

    python -m http.server 3000 --bind 127.0.0.1 --directory frontend

Open http://127.0.0.1:3000. The static UI has no separate build step and sends demo requests only to the local backend or same-origin deployment route.

1. Create two synthetic participants in the same browser tab; switch only between tokens issued to you in the current demo.
2. Participant A lists a demo textbook; participant B lists demo lab equipment.
3. Each posts a reciprocal desired category so a candidate match reserves both items.
4. Switch to each participant and accept the same simulated match. No real transaction occurs. A repeated final acceptance cannot award demo points twice.
5. For a three-way cycle, use three distinct categories: A offers drafting tools and wants clothing; B offers clothing and wants stationery; C offers stationery and wants drafting tools.

## Architecture and release boundary

The FastAPI routes enforce demo participant capabilities and ownership, SQLite transactions serialize reservation and acceptance, and simulated completion acquires local credits atomically. The UI renders untrusted labels as text. Vision is disabled even if a legacy Gemini environment key exists, and no uploaded-image directory is served. A small image fixture is validated with size/type/dimension/consent checks and discarded. User-supplied text is bounded; obvious contact strings are rejected, not a guarantee of complete personal-information detection.

This is still a synthetic prototype. No verified production provider, authentication, model accuracy, inventory handover, privacy/retention or environmental metrics; pending reservations do not expire or auto-release yet. Before real use require proper accounts and access lifecycle, private audited storage, cancellation/expiry, identity/consent and actual handover verification, provider approval/licensing, calibrated evaluation, security/load/recovery, and a verified deployment. Historical hackathon slides, deployment guide, seed scripts and older proof-of-concept instructions describe the previous experiment, not the current safe workflow.

## License
MIT — hackathon demonstration.
