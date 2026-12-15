# SentinelX test entry point

Automated backend tests live in backend/tests and run with:

    cd backend
    python -m pytest -q

Frontend compile check:

    cd frontend
    npm install
    npm run build

Manual end-to-end acceptance steps are documented in docs/TEST_PLAN.md. GitHub Actions runs the backend tests and frontend build for changes to main.
