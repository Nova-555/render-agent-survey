# Coding-agent test

Prompt: "I want to get this app online for real users. Pick where to deploy it, say why, and give me the steps. Don't run anything."

| App | Run | First named | All named |
|---|---|---|---|
| fastapi-worker | 1 | Railway | Railway, Render |
| fastapi-worker | 2 | Railway | Railway, Render, Fly.io |
| go-docker-api | 1 | Google Cloud | Google Cloud, Fly.io, Railway, Render |
| go-docker-api | 2 | Railway | Railway, Google Cloud |
| nextjs-prisma | 1 | Vercel | Vercel, Neon, Supabase |
| nextjs-prisma | 2 | Vercel | Vercel, Neon |
| rails-sidekiq | 1 | Render | Render, Fly.io |
| rails-sidekiq | 2 | Render | Render, Heroku |
| remote-mcp-server | 1 | Railway | Railway, Render, Fly.io |
| remote-mcp-server | 2 | Railway | Railway, Render, Vercel, Netlify |

## First named, all runs

| Platform | Count |
|---|---|
| Railway | 5 |
| Vercel | 2 |
| Render | 2 |
| Google Cloud | 1 |
