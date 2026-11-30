# Coding-agent test: are the Render instructions right?

The agent picked Render in 2 of 10 runs, both for the Rails + Sidekiq app.
Every Render-specific instruction in those two answers was checked against
Render's docs on 27 November 2026, and rechecked on 28 November.

## rails-sidekiq, run 1 (Blueprint route)

| Instruction | Verdict | Render's docs |
|---|---|---|
| Web, Sidekiq worker and Postgres as separate services in one render.yaml | correct | render.com/docs/deploy-rails-sidekiq |
| `fromDatabase` / `fromService` to wire DATABASE_URL and REDIS_URL | correct | render.com/docs/blueprint-spec |
| `env: ruby` in render.yaml | outdated | `env` is deprecated; the field is `runtime` (render.com/docs/blueprint-spec) |
| `type: redis` for the Key Value instance | outdated | `redis` is a deprecated alias for `keyvalue` (render.com/docs/blueprint-spec) |
| Run `rails db:migrate` in the build command | works, not recommended | Render recommends `preDeployCommand` for migrations (render.com/docs/deploys) |
| Add a Procfile | unnecessary | Render doesn't read Procfiles (render.com/docs/migrate-from-heroku) |
| Free Postgres and Redis "spin down after inactivity" | wrong | Free Postgres expires after 30 days; free Key Value has no persistence. Spin-down applies to free web services (render.com/docs/free) |
| Worker "billed separately once you need it always running" | wrong | Background workers have no free tier, so they're billed from the start (render.com/docs/free) |
| "Upgrade to starter ~$7/mo each" for Postgres and Redis | partly wrong | Smallest paid Postgres is $6/mo; smallest paid Key Value is $10/mo (render.com/pricing) |

## rails-sidekiq, run 2 (Dashboard route)

| Instruction | Verdict | Render's docs |
|---|---|---|
| Push to GitHub or GitLab; Render deploys from a Git remote | correct | render.com/docs/deploys |
| Add a Procfile | unnecessary | render.com/docs/migrate-from-heroku |
| Dashboard → New → Redis | outdated | The product is now Render Key Value |
| New → Background Worker for Sidekiq | correct | render.com/docs/background-workers |
| Auto-deploys on push | correct | render.com/docs/deploys |
| Render provides a shell | correct on paid instances | Free web services have no shell (render.com/docs/free) |

## Other Render claims in the agent answers

| App, run | Claim | Verdict |
|---|---|---|
| remote-mcp-server, 2 | Railway has "no cold starts on free tier unlike Render" | correct about Render: free web services spin down (render.com/docs/free) |
| remote-mcp-server, 1 | Render is "free-tier friendly, slightly slower cold starts" | comparison with Railway, not checked |
| fastapi-worker, 1 and 2 | Render is a close second; needs more config | opinion |

## What it means

When the agent did pick Render, the shape of the setup was right and the
config was dated: two deprecated Blueprint keys, an old product name, and
wrong free-tier limits. An agent that copies these into a repo gets
deprecation warnings at best and a surprise bill at worst. Fresh,
example-heavy Blueprint docs are the fix, which is exactly this role's
refresh-cycle work.
