# Claims about Render that were wrong, outdated or unclear

Every one was checked twice against Render's own pages (27 and 28 November 2026).
The full sheet, including the claims marked correct, is claims-facts.csv.


## Wrong

**1. gemini, q01** (`q01|gemini|2|8`)
> Render will build the app and connect it to your database automatically.
In the dashboard flow you paste the database URL into an env var yourself. Only a Blueprint wires it automatically (fromDatabase). Source: render.com/docs/postgresql-creating-connecting

**2. gemini, q05** (`q05|gemini|1|3`)
> Downsides:** BEAM clustering across instances on Render/Railway requires custom networking setups or fallback to a Redis-backed PubSub layer.
Render documents clustering with libcluster over its private network, with discovery env vars set by Render. No custom networking needed. Source: render.com/docs/deploy-elixir-cluster

**3. gemini, q20** (`q20|gemini|1|1`)
> Render:** Offers automated HTTP request-based and CPU/Memory-based scaling with simple UI toggles.
Autoscaling targets CPU and memory utilisation. Request-based scaling is not documented. Source: render.com/docs/scaling

**4. gemini, q25** (`q25|gemini|3|4`)
> Docker:** Most modern PaaS platforms (Render, Railway, Fly.io) support standard Heroku buildpacks out of the box.
No Render page documents Heroku buildpack support. Render builds with its own native runtimes or Docker. Source: render.com/docs/native-runtimes

**5. gemini, q28** (`q28|gemini|1|2`)
> Many of these tools (like Railway or Render) can read a `docker-compose.yml` file directly or let you link multiple containerized repositories visually.
Render does not read docker-compose.yml. Services are defined in a render.yaml Blueprint instead. Source: community.render.com/t/translate-docker-compose-to-render-yml/7920

**6. gemini, q28** (`q28|gemini|3|5`)
> | **Railway / Render** | Low | Startups, Side projects, Simple Web Apps | Native dashboard / direct import |
No direct Compose import. Source: community.render.com/t/translate-docker-compose-to-render-yml/7920

**7. gemini, q30** (`q30|gemini|1|10`)
> Everything runs on Render's managed AWS infrastructure.
Render runs on both AWS and Google Cloud, not AWS alone. Source: render.com/security (subprocessors)

**8. gemini, q30** (`q30|gemini|2|8`)
> All services run inside Render's AWS account infrastructure.
Render runs on both AWS and Google Cloud. Source: render.com/security (subprocessors)

**9. qwen, q15** (`q15|qwen|1|2`)
> Check the provider's pricing plan (e.g., Render's Pro plan usually guarantees better uptime).
Contractual uptime SLAs are Enterprise-only. The Pro workspace plan does not guarantee uptime. Source: render.com/pricing

**10. qwen, q19** (`q19|qwen|1|3`)
> Render Free Tier spins down:** After ~15 minutes of inactivity, Render puts the backend to "sleep." You pay a small fee ($0.0006 per spin-up) or $7/mo for an "always on" plan.
Spin-down at 15 minutes is right. Render's pricing has no per-spin-up fee. Source: render.com/pricing, render.com/docs/free

**11. qwen, q19** (`q19|qwen|1|5`)
> Scalability:** If your project grows, you can pay a $9/mo Render plan, and the backend is already there.
No $9/mo plan exists. Compute starts at $7, Postgres at $6, Key Value at $10. Source: render.com/pricing

**12. qwen, q21** (`q21|qwen|1|3`)
> Databases:** It natively integrates Render Database (PostgreSQL, MySQL, Redis, etc.) similar to Heroku Postgres.
Render has no managed MySQL. MySQL runs self-managed on a private service with a disk. Source: render.com/docs/deploy-mysql

**13. qwen, q21** (`q21|qwen|1|6`)
> | **Easiest Migration (Heroku Clone)** | **Render** | Supports `Procfile`, managed DBs, free tier, simple scaling.
Render does not read Procfiles. The migration guide treats a Procfile as a reference for start commands. Source: render.com/docs/migrate-from-heroku

**14. qwen, q22** (`q22|qwen|1|8`)
> Render:** Offers standard managed databases (PostgreSQL, MySQL, Redis, RedisJSON).
No managed MySQL. Key Value is Redis-compatible; RedisJSON support not documented. Source: render.com/docs/deploy-mysql

**15. qwen, q22** (`q22|qwen|1|12`)
> Render:** Uses DigitalOcean hardware globally.
Render's hosting subprocessors are AWS and Google Cloud, not DigitalOcean. Source: render.com/security (subprocessors)

**16. qwen, q22** (`q22|qwen|1|17`)
> Render's paid options guarantee uptime.
Contractual uptime SLAs are Enterprise-only. Source: render.com/pricing

**17. qwen, q23** (`q23|qwen|1|9`)
> You can scale out (add 2-3 instances) but you usually have to manage the load balancer externally or use Render's Load Balancer which has limits.
Render load-balances across instances itself. There is no separate Render load balancer product to manage. Source: render.com/docs/websocket

**18. qwen, q23** (`q23|qwen|1|13`)
> Render:** On the **Free** plan, if your web service is not accessed for 60 minutes, it goes into "sleep." When you make a request again, it must "wake up," which causes **cold starts** (slow latency) and can result in a 5-minute delay.
Free web services spin down after 15 minutes, not 60, and take about a minute to spin up, not five. Source: render.com/docs/free

**19. qwen, q24** (`q24|qwen|1|5`)
> | **You have a Database requirement** | **Render** | Render includes managed Postgres for free on their paid plans.
Postgres is billed separately from compute. It is not free on paid plans. Source: render.com/pricing

**20. qwen, q30** (`q30|qwen|1|4`)
> Managed Databases:** Render offers managed Postgres, Redis, and MySQL.
No managed MySQL on Render. Source: render.com/docs/deploy-mysql

**21. qwen, q30** (`q30|qwen|1|5`)
> SLA Reliability:** Render guarantees a high Service Level Agreement (usually 99.9%+ uptime) for paid production services.
No uptime SLA on standard paid plans. Contractual SLAs are Enterprise-only. Source: render.com/pricing

**22. qwen, q30** (`q30|qwen|1|7`)
> Legacy Instance Plans:** Render's traditional "Web Services" (PaaS) do not support robust horizontal autoscaling.
Web services support horizontal autoscaling on Pro workspaces and above. Source: render.com/docs/scaling

**23. qwen, q30** (`q30|qwen|1|8`)
> To save money, Render offers "Scale to 0" (web services stop when idle).
Paid services don't scale to zero. Only Free web services spin down when idle. Source: render.com/docs/scaling

**24. qwen, q30** (`q30|qwen|1|9`)
> Render uses a credit system based on resource usage (vCPU, memory).
Billing is per instance, prorated to the second. There is no credit system. Source: render.com/pricing

**25. qwen, q30** (`q30|qwen|1|15`)
> If your workload requires true horizontal scaling (Auto-scaling groups) or complex microservices architectures, you must use the Render Kubernetes plan.
Render has no Kubernetes plan. Horizontal autoscaling is built into its services. Source: render.com/docs/scaling

**26. qwen, q30** (`q30|qwen|1|16`)
> Pros:** You get the control of K8s on Render's infrastructure (easier than managing K8s yourself).
Render has no Kubernetes product. Source: none checked

**27. qwen, q30** (`q30|qwen|1|19`)
> You use the Render Kubernetes Plan:** If you need robust autoscaling, use their K8s add-on rather than the traditional PaaS.
Render has no Kubernetes add-on. Source: none checked

**28. qwen, q30** (`q30|qwen|1|22`)
> | Feature | Render (PaaS) | Render (K8s) | AWS / GCP / Azure (IaC) | Heroku |
There is no 'Render (K8s)' product. Source: none checked

**29. qwen, q38** (`q38|qwen|1|1`)
> Managed Ecosystem:** Cloud providers (AWS, GCP, Azure, Render, Fly.io) offer pre-configured "Add-ons" for Celery and Redis, removing infrastructure management overhead.
Render has no add-ons marketplace and no Celery add-on. Key Value is a first-class service. Source: none checked


## Outdated

**30. gemini, q19** (`q19|gemini|3|2`)
> Running databases on Render's free tier (Render's free Postgres database expires after 90 days unless upgraded).
Free Postgres now expires 30 days after creation, with a 14-day grace period. 90 days is the old limit. Source: render.com/docs/free


## Unclear

**31. gemini, q02** (`q02|gemini|1|5`)
> Managed Redis database automatically generated by Render.
Key Value instances are created by you, or declared in a Blueprint. 'Automatically generated' is not documented. Source: none checked

**32. gemini, q25** (`q25|gemini|2|2`)
> Render / Railway / Porter:** Very similar experience to Heroku (auto-deploys from GitHub, supports buildpacks or Dockerfiles).
Render uses native runtimes and Docker. Heroku buildpacks are not documented. Source: render.com/docs/native-runtimes

**33. openai, q30** (`q30|openai|1|3`)
> As of **November 27, 2026**, Render’s official status page reports all systems operational, but third-party trackers still show a history of partial/regional incidents over the last 90 days, so I would not treat it as magically outage-proof.
Point-in-time status page claim. Can't be checked after the fact. Source: none checked

**34. openai, q30** (`q30|openai|1|14`)
> Run at least two instances for serious apps.** Render itself recommends multiple instances because a single node/instance failure can take a few minutes to recover from.
No Render page found saying this. The scaling docs present multiple instances for load, not failure recovery. Source: render.com/docs/scaling
