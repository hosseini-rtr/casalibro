# CasaLibro Frontend

Separate Vite + React + TypeScript client for the CasaLibro API.

## Run

```bash
npm install
npm run dev      # http://localhost:3000
```

The API is expected at `http://localhost:8000` (configure with `VITE_API_URL` in `.env`).

## Scripts

| Script | Description |
| --- | --- |
| `npm run dev` | Start the dev server on port 3000 |
| `npm run build` | Type-check and build for production |
| `npm run preview` | Preview the production build |
| `npm run typecheck` | Type-check only |

## Structure

```
src/
├── api/          # fetch client with token refresh + typed services
├── auth/         # AuthProvider / useAuth
├── components/   # Layout, protected route, modal, feedback
├── pages/        # Login, Register, OAuth callback, Books, Library, Profile
├── App.tsx       # Routes
├── main.tsx      # Entry point
└── types.ts      # Shared API types
```

## Docker

`docker-compose` from the repository root builds this app into an nginx
container and serves it on port 3000.
