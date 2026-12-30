# Liz X

Beauty house site for the floor (wigs, cosmetics, kits) and the chair (installs, revamps, lashes, nails). The house is in Old GRA, Port Harcourt. Money is whole naira. Times on the chair are Africa/Lagos.

Sanic serves the API. Vite serves the site in development and proxies `/api`. Production hosting of the built frontend is not wired yet — see [Production](#production).

## What it does

- Floor: products with stock, categories, and a product page.
- Menu: services with price and duration.
- Basket: guest cart keyed by a browser session, merged into the account on sign-in.
- Checkout: Paystack when `PAYSTACK_SECRET_KEY` is set, otherwise a labelled desk simulation that still creates the order and moves stock.
- Chair: open hours, 30-minute slots, no double-booking a stylist, Google Calendar link and an `.ics` download.
- Reminders: APScheduler, inside the one Sanic process, writes an in-app note about 24 hours and again about 2 hours before a chair.
- Desk: staff see orders, chairs, and the floor. Managers edit stock and the menu and can read the people book. The founder changes roles, who is bookable, and who is locked out.
- Auth: email and password. A signed token lives in an httpOnly cookie and is also returned to the browser so the preview can send `Authorization: Bearer`.

Pages: `/` house, `/shop`, `/shop/$slug`, `/services`, `/book`, `/cart`, `/checkout`, `/login`, `/account`, `/admin`.

## First run

You need Python 3.13 (the project pins `requires-python = ">=3.13"`) and Node. [`uv`](https://docs.astral.sh/uv/) installs the Python side. `just` is optional; a copy is checked in at `scripts/just`.

```sh
uv sync
cd fe && npm install && cd ..
just dev
```

If `just` is not on your PATH:

```sh
scripts/just dev
# or
sh scripts/dev.sh
```

| Process | Address | Log |
| --- | --- | --- |
| Sanic API | http://127.0.0.1:8090 | `/tmp/lizx-api.log` |
| Vite site | http://127.0.0.1:8080 | `/tmp/lizx-fe.log` |

Open **http://127.0.0.1:8080**. The site calls `/api`, and Vite forwards that to port 8090. Do not open the API port in the browser expecting the house pages.

`scripts/dev.sh` is only a starter. It creates `data/`, starts the API if `GET /api/health` is down, waits up to about 20 seconds, then starts Vite if port 8080 is down. Run it again and it leaves a healthy process alone. It exits after launching; the two servers keep running. It is not used in production.

Tables are created from the models on startup (`generate_schemas`). With no Postgres variables, the file is `data/lizx.sqlite`. The first boot also seeds the floor, four people, one upcoming chair, and one fulfilled order. Seeding does nothing if a product already exists.

## Everyday commands

```sh
just dev       # API + Vite, background, idempotent
just api       # Sanic in the foreground. Logs stay in this terminal.
just seed      # create tables and seed, only if the floor is empty
just fe-check  # tsc --noEmit in fe/
```

Foreground, two terminals, when you want the traceback in front of you:

```sh
uv run liz-x
cd fe && npm run dev
```

Stop a background pair started by `dev.sh` by the port, not by killing a parent script (the script has already exited):

```sh
# Linux / macOS. Confirm the command before you kill it.
lsof -ti :8090 -ti :8080 | xargs kill
```

Frontend checks and a static build:

```sh
cd fe
npm run typecheck
npm run generate-routes   # after adding or renaming a file in fe/src/routes
npm run build             # output in fe/dist
npm run preview           # serves the build on 127.0.0.1:8081, still needs the API
```

## Operating the house

Seeded desk cards. Change the passwords before a real launch. They are created only on an empty database.

| Person | Email | Password | Role |
| --- | --- | --- | --- |
| Adaeze Okonkwo, founder | ada@lizx.studio | chair-ada | superadmin, bookable |
| Nneka Bassey, floor manager | nneka@lizx.studio | chair-nneka | manager, bookable |
| Chichi Eze, stylist | chichi@lizx.studio | chair-chichi | employee, bookable |
| Amaka Cole, guest | amaka@lizx.studio | chair-amaka | customer, one chair and one past order |

Anyone can register at `/login`. A new account is a customer and is not bookable.

| Role | Shop and book | Own orders, chairs, reminders | Every order and chair, floor list, mark orders, run reminders | Stock and menu | People book | Change role, bookable, active |
| --- | --- | --- | --- | --- | --- | --- |
| customer | yes | yes | no | no | no | no |
| employee | yes | yes | yes | no | no | no |
| manager | yes | yes | yes | yes | yes (read) | no |
| superadmin | yes | yes | yes | yes | yes | yes |

The founder cannot demote the last active superadmin, and cannot deactivate their own account.

Hours, in `src/liz_x/studio.py`: Tuesday–Saturday 9:00–18:00, Sunday 12:00–16:00, Monday closed. A slot is offered only if the whole service fits before close, it starts at least 30 minutes from now, and the stylist is free. Slots step every 30 minutes. Guests can book without an account; the email on the form is how that chair is found later. A customer can cancel their own requested or confirmed chair. Staff set any status: requested, confirmed, completed, cancelled, no_show.

Checkout without Paystack stays on `/checkout` and shows a demo confirmation. The reference looks like `demo_…`. With a secret key, the browser is sent to Paystack and returns to `/checkout?reference=…`. Amounts are naira in the database and kobo on the Paystack wire (`naira * 100`). Stock is reduced when an order becomes paid, and the product log records a sale.

Reminders are not email or SMS. They are rows the signed-in client sees on `/account`, and staff see on the desk. The job runs every minute, and once on startup. A chair has to be requested or confirmed, in the future, and inside 24 hours. `POST /api/admin/reminders/run` (staff) runs the same pass on demand.

## Configuration

Copy what you need into a `.env` at the project root. `python-dotenv` loads it when the API starts. `.env` is gitignored.

| Variable | Required | Meaning |
| --- | --- | --- |
| `DATABASE_URL` or `POSTGRES_URL` | no | Postgres URL. `postgresql://` is rewritten to `postgres://` for Tortoise. |
| `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DATABASE` (or `DB_NAME`) | no | Used together if no URL is set. `DB_PORT` defaults to 5432. |
| `PAYSTACK_SECRET_KEY` | no | Absent means demo checkout. Present means live initialize, verify, and webhook checks. |
| `PAYSTACK_CALLBACK_URL` | no | Overrides the return URL. Default is `{origin}/checkout?reference=…`. |
| `LIZX_SECRET` | no | Signs session tokens. If unset, a random key is written to `data/secret` and reused. Set this in any real deploy, and keep it stable or every session dies on restart. |
| `LIZX_COOKIE_SECURE` | no | `1` sets the `Secure` flag on `lizx_token`. Leave unset on plain HTTP or the browser will drop the cookie. |
| `HOST` | no | Bind address. Default `0.0.0.0`. |
| `PORT` | no | API port. Default `8090`. The Vite proxy is hardcoded to 8090, so change both if you move it. |

Webhook for Paystack: `POST /api/payments/webhook`, signature header `x-paystack-signature`, HMAC-SHA512 of the raw body with the secret key.

There is no Casbin file. Roles are checked in the handlers. The old migrations in `src/migrations` are sketches of the first products endpoint. They are not applied. Schema comes from the models.

## Layout

```
justfile                 everyday commands
scripts/dev.sh           start API and Vite if they are down
scripts/just             just, if your machine does not have it
src/liz_x/__init__.py    process entry, tortoise, seed, scheduler
src/liz_x/models.py      tables
src/liz_x/views/api.py   every /api route
src/liz_x/ops.py         cart, checkout, slots, Paystack
src/liz_x/auth.py        passwords and tokens
src/liz_x/scheduler.py   reminder job
src/liz_x/seed.py        opening floor
src/liz_x/studio.py      address and hours
fe/                      React, TanStack Router, TanStack Query, Tailwind
data/                    sqlite, secret. Not committed.
```

API responses are `{"data": ...}` or `{"error": "..."}`. The browser sends `X-Lizx-Session` (cart) and, when signed in, `Authorization: Bearer`. Useful probes:

```sh
curl -s http://127.0.0.1:8090/api/health
curl -s http://127.0.0.1:8090/api/products
curl -s http://127.0.0.1:8090/api/services
curl -s "http://127.0.0.1:8090/api/availability?service=frontal-wig-install&date=2026-12-30"
```

A product or service key may be the slug or the UUID.

## Troubleshooting

**`just: command not found`.** Use `scripts/just` or `sh scripts/dev.sh`. The checked-in binary is the Linux build.

**`uv` cannot find Python 3.13.** `uv python install 3.13` then `uv sync` again. The lockfile will not install on 3.10 or 3.11.

**Port 8080 or 8090 already in use.** `dev.sh` treats a live health check as success and will not replace a stranger process. If the page is wrong, see who owns the port (`lsof -i :8080` and `lsof -i :8090`), stop it, and start again. Vite is `strictPort: true`, so it will not quietly move to 8081.

**The site loads and every request fails.** The API is down or not on 8090. `curl -s http://127.0.0.1:8090/api/health` should return JSON. Read `/tmp/lizx-api.log`. A proxy error in the Vite log (`/tmp/lizx-fe.log`) means the same thing.

**`dev.sh` returns and the site is still dead.** The script does not fail the shell if the API never becomes healthy; it still tries to start Vite. Read `/tmp/lizx-api.log`. Run `uv run liz-x` in the foreground so the traceback is not hidden.

**Login appears to work, then `/account` says you are signed out.** On HTTPS, set `LIZX_COOKIE_SECURE=1`. On HTTP, leave it unset. The SPA also stores the token in `localStorage` under `lizx_token`. Clearing site data drops both the session cart (`lizx_sid`) and the token.

**Every restart signs everyone out.** `LIZX_SECRET` is unset and `data/secret` was deleted. Set `LIZX_SECRET` to a long random string and keep it.

**Seed did not run, or `just seed` changed nothing.** Seeding stops as soon as any product exists. To start over on SQLite, stop the API and remove the file:

```sh
rm -f data/lizx.sqlite
uv run liz-x
```

Do not delete a Postgres database you care about. There is no automatic wipe.

**Postgres URL is set but boot fails.** The URL must be reachable from this machine, the database must already exist, and the user needs permission to create tables. A `postgresql://` URL is accepted. If both a URL and `DB_HOST` are set, the URL wins. Unset every database variable to fall back to SQLite.

**Old columns, "no such column", or a half-migrated SQLite file.** `generate_schemas` creates missing tables. It does not alter columns you renamed. For a local desk, stop the API and delete `data/lizx.sqlite`. For Postgres, change the table yourself or start from an empty database. Do not run `src/migrations` against the current models; they describe an older shape.

**Monday has no slots, or a long service has none late in the day.** The house is closed Monday. A 150-minute install will not be offered at 16:30. Slots also hide anything starting in the next 30 minutes.

**Two chairs on one stylist.** Staff-specific bookings block that person. A chair with no stylist blocks the slot more broadly. If this looks wrong, check appointment status: cancelled and no-show do not hold the chair. Requested, confirmed, and completed do.

**Demo checkout never becomes paid.** On the checkout page, confirm the simulated charge. Staff can also `PATCH /api/orders/<reference>` with `{"status":"paid"}`. That calls the same stock path as a real payment. Marking a pending order paid from the desk is a real stock movement, not a label change.

**Paystack initialize fails.** The log or the API error string is Paystack's message. Typical causes: test vs live key mismatch, amount of 0, or the secret key not loaded because the API was started before `.env` existed. Restart the API after changing `.env`.

**Webhook returns 400.** The signature did not match `PAYSTACK_SECRET_KEY`. The dashboard endpoint must be the public `POST /api/payments/webhook`, and the raw body must not be re-encoded by a proxy.

**Reminders never appear.** The chair must be requested or confirmed, in the future, and within 24 hours. The scheduler only runs inside the Sanic process, and only when `single_process` stays true (it does in `main`). Restarting the process runs one pass immediately. Reminders are in-app, not email. Sign in as the client, or as staff, and open the account or the desk.

**A new route 404s on the client.** Routes are files in `fe/src/routes`. The router plugin regenerates `fe/src/routeTree.gen.ts` when Vite starts. If you added a file while Vite was down, start it again, or run `npm run generate-routes` in `fe/`.

**`npm run typecheck` fails after a route change.** Regenerate the route tree, then typecheck. Do not hand-edit `routeTree.gen.ts`.

**Basket vanished.** The cart is tied to `localStorage` key `lizx_sid`. A new browser profile is a new cart. Signing in merges the guest cart into that user.

**`ModuleNotFoundError: liz_x`.** Run commands through `uv run` from the project root so the editable install is on the path. `uv sync` if `.venv` is missing.

## Production

Not finished, on purpose.

- Run one API process: `uv run liz-x`. Do not scale Sanic workers above 1 while the scheduler lives in-process, or reminders will double.
- Put Postgres in `DATABASE_URL`, set `LIZX_SECRET`, and set `LIZX_COOKIE_SECURE=1` behind HTTPS.
- Set `PAYSTACK_SECRET_KEY` and point the Paystack webhook at the public API.
- Build the site with `cd fe && npm run build`. Something still has to serve `fe/dist` and proxy `/api` to the Sanic port. Vite is the development server only.
- Change the four seeded passwords, or start from an empty database and create the founder yourself.

## Stack

Python 3.13, uv, Sanic, Tortoise ORM, APScheduler, Pydantic. React 19, TanStack Router, TanStack Query, Tailwind, Vite. SQLite for a desk, Postgres when configured. No TanStack Start. No Casbin.
