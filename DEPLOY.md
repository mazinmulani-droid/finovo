# Deploy Finovo

`render.yaml` describes both parts, so Render creates them together on the free plan.

| Part | Address |
|---|---|
| Website | https://finovo-web.onrender.com |
| API | https://finovo-api.onrender.com |

1. Render → **New** → **Blueprint** → choose this repository → **Deploy**.
2. Open `/health` on the API. It should say `{"status":"ok"}`.

Every push to `main` deploys again.

## Settings

| Name | Needed? | What it does |
|---|---|---|
| `JWT_SECRET` | Yes, Render creates it | Signs logins. The server does not start without it. |
| `CORS_ORIGINS` | Yes, in `render.yaml` | The website that may call the API |
| `VITE_API_BASE_URL` | Yes, in `render.yaml` | Tells the website where the API is (read when building) |
| `GEMINI_API_KEY` | No | AI summaries. Without it, simple rules are used. |
| `NEWSDATA_API_KEY` | No | News headlines |
| `DATABASE_URL` | No | PostgreSQL address. Without it, accounts are lost on restart. |

## Common problems

- **The first click takes up to a minute:** the free server sleeps after 15 minutes without visitors.
- **"Data providers are busy":** Yahoo limits shared servers. Wait two minutes and try again.
- **CORS error in the browser:** the website address changed. Update `CORS_ORIGINS`.
