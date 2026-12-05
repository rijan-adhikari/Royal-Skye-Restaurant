# Vercel deployment

- The FastAPI service is deployed from the `backend` project root.
- `api/index.py` exports the existing FastAPI application.
- `DATABASE_URL` is supplied by Vercel Environment Variables and must never be committed.
- Preview deployments use the Neon restore-test branch; production deployments use the Neon production branch.
- Keep Render running until the SQL restore and end-to-end POS acceptance checks pass.

- The administrator-only plain SQL importer uses `RESTORE_DATABASE_URL` to target the empty Neon production branch and refuses non-empty targets.
- Import the `.sql` backup from the administrator Backup & Restore screen; inspect it before confirming the restore.

- Vercel rewrites preserve the original FastAPI route path in the internal `__vercel_path` parameter; the API middleware restores it before route matching.
