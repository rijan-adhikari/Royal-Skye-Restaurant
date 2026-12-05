# Vercel deployment

- The FastAPI service is deployed from the `backend` project root.
- `api/index.py` exports the existing FastAPI application.
- `DATABASE_URL` is supplied by Vercel Environment Variables and must never be committed.
- Preview deployments use the Neon restore-test branch; production deployments use the Neon production branch.
- Keep Render running until the SQL restore and end-to-end POS acceptance checks pass.
