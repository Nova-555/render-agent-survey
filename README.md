# render-agent-survey

When a developer asks an AI assistant or a coding agent where to deploy
something, does Render come up? Is it the first platform named? What gets
cited, and is what the answer says about Render correct?

This repo asks 40 real-world deploy questions to several engines, keeps every
answer, and counts. A second test opens five small apps in Claude Code and
asks it to get each one online.

Independent study by Matthew Pettigrew. Not affiliated with Render.

**Results:** `results/summary.md` has the numbers, `results/agent-test-claims.md`
has the coding-agent findings, and `results/claims-flagged.md` lists every
claim about Render that was wrong, outdated or unclear.

## What's measured

Per engine:

1. **Render named.** Share of answers that name Render at all.
2. **Render named first.** Share where Render is the first platform named, a
   proxy for the recommendation.
3. **Citations.** Share of answers citing render.com, and render.com's share
   of all cited domains.
4. **Accuracy.** Every sentence that makes a checkable claim about Render is
   checked against Render's own docs and given a verdict and a source. See
   the method notes below for how that check was done.

Then the gap map: which platforms get named first instead, which domains get
cited instead, and which questions Render rarely appears in. That table is
the start of a content backlog.

Three questions name Render (q22, q23, q30). They count for citations and
accuracy, not for mention rates.

## Engines

| Engine | How | Search |
|---|---|---|
| openai | Responses API with the web search tool | yes |
| gemini | Gemini API with Google Search grounding | yes |
| claude | Claude Code in print mode, from an empty folder | yes, WebSearch |
| qwen | Local Qwen 3.5 9B through LM Studio | no, a training-data baseline |

**How the results are reported.** The headline is one answer per question
from each of the three frontier engines (OpenAI, Gemini and Claude Code),
their first run. Gemini answered every question three times, and its runs 2
and 3 are reported as a stability check: Render was named in 32, 31 and 31
of the 37 neutral questions. Qwen, a small model with no web search, is
reported separately as a baseline, because it isn't where developers ask.

## Run it

Everything runs from Terminal in this folder. PyYAML is the only dependency.

**1. Keys, for this Terminal session only. Never put them in a file.**

    export OPENAI_API_KEY="..."
    export GEMINI_API_KEY="..."

Claude Code uses your Claude subscription and needs no key. Run `claude` once
first if you haven't signed in on this machine.

**2. Qwen.** On the Mac mini, open LM Studio, load Qwen, go to the Developer
tab, start the server and turn on Serve on Local Network. In config.json,
change qwen's url from `localhost` to the Mac mini's address, for example
`http://mac-mini.local:1234/v1/chat/completions`. Skip this and leave qwen
out of the run if you'd rather.

**3. Check every engine with one small call.**

    python3 run.py check

Each engine should say OK, and the three search engines should return
citations. If OpenAI rejects the tool, or a model name is out of date, fix
config.json and check again.

**4. Run the survey.** It's safe to stop and restart: anything done is skipped.

    python3 run.py run --engines openai,gemini
    python3 run.py run --engines claude
    python3 run.py run --engines qwen
    python3 run.py status

Claude Code answers count against your plan's usage. If you hit the limit,
stop and run the rest later.

**5. Run the coding-agent test.**

    python3 agent_test.py

It copies each app in `sample-apps/` to an empty folder and asks Claude Code
to pick a host and plan the deploy. It can read files and search, but it has
no shell and no edit tools, so it can't deploy anything.

**6. Extract, review, score.**

    python3 extract.py
    # open results/claims-facts.csv and fill in verdict:
    # correct, wrong, outdated, unclear, or n/a for a sentence with no checkable claim
    python3 extract.py   # keeps your verdicts
    python3 score.py

Read `results/summary.md` and `results/agent-test.md`. `results/README.md`
says what every results file is.

## Tests

    python3 -m unittest discover tests

These run offline against fixture responses, so a parser change that breaks
counting shows up before a paid run does.

## Method notes and disclosures

- **Who ran this.** Matthew Pettigrew, as a work sample while applying to
  Render's Senior Content Engineer role. Read the questions with that in
  mind; they were written to be neutral and are all in `queries.yaml`.
- **When.** Every answer was collected on 27 November 2026, from Vancouver,
  Canada.
- **Settings.** Each API ran with its default temperature and its search
  tool switched on (OpenAI and Gemini). Claude Code ran headless with
  WebSearch allowed, from an empty folder. Qwen ran locally with no search.
- **Gemini searched on 33 of its 120 answers** across three runs. The model
  decides when to ground an answer; the rest came from training data.
- **Claude Code setup.** Default model, Sonnet 4.6, on the author's Claude
  plan. Its MCP connections (Claude Docs, ui.sh, Ahrefs, Google) include
  nothing from Render, and print mode allowed only WebSearch and WebFetch.
- **Claude Code mostly answered from memory.** 6 of 40 answers carried a
  link. On q18 it answered about its own background tasks, and on q36 it
  said it didn't know OpenClaw. Both are kept and counted as written.
- **"Named first" is a proxy.** In a hand check of 40 answers it matched the
  answer's one clear pick in 20 of 22; the other 18 made no single pick.
  See `results/proxy-check.md`.
- **How the fact check worked.** Every claim got a verdict and a source
  link against render.com on 27 November. On 28 November every claim marked
  wrong, outdated or unclear was checked again against Render's own pages,
  and 13 verdicts changed. Each note in `results/claims-facts.csv` says which
  check set it. Four claims stay unclear because Render's public pages
  don't settle them.
- **Recent launches.** Render Sandboxes is in public beta. A model trained
  before it launched can't know about it, so a gap on agent sandbox
  questions is expected. That makes it a launch-content gap, not a sign the
  product is unknown for good.
- **Small samples.** Headline rates are over 37 neutral questions per
  engine and come with 95% confidence ranges in `results/summary.md`.
  Differences inside overlapping ranges are noise.

## Limits, stated up front

- One snapshot, from one location and one set of accounts. Answers change
  week to week.
- API answers with search on aren't identical to what a signed-in user sees
  in the consumer apps.
- 40 questions is a sample, not the long tail.
- "First named" is a text position, not a reading of intent.
- Platform detection is a fixed list in extract.py. A platform missing from
  the list is invisible to the counts. Add it and re-run extract.py.
- Nothing here shows that a content change caused a citation change. That
  takes repeated runs before and after.

## Next

Run it weekly as a Render cron job, so the numbers become a trend instead of
a snapshot. That needs somewhere durable for results (Render Postgres, or a
commit back to this repo), because a cron job's disk doesn't persist.
