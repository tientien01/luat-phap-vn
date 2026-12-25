# LuatGT web

Vite + React + TypeScript SPA (SPEC §8.2, §10; look: `../DESIGN.md`).

```bash
npm ci
npm run dev                  # http://localhost:5173, /api → localhost:8000
API_PROXY=https://<api> npm run dev   # proxy to a deployed API instead
npm test                     # Vitest
npm run lint && npm run build
E2E_BASE_URL=http://localhost:5173 npx playwright test   # real API
DEMO=1 E2E_BASE_URL=<site> npx playwright test demo     # records ../docs/media/demo.gif source video
(cd .. && uv run python -m luatgt.api.openapi)  # after the FastAPI schema changes
npm run gen:api              # then the types from openapi.json
```

`/playground` (dev only) shows every answer state from real API answers in
`src/fixtures`. Production builds read `VITE_API_BASE` (the API origin) and
`VITE_DATA_DATE`.
