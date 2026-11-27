# render-agent-survey

When a developer asks an AI assistant or a coding agent where to deploy
something, does Render come up? Is it the first platform named? What gets
cited, and is what the answer says about Render correct?

This repo asks 40 real-world deploy questions to several engines, keeps every
answer, and counts. A second test opens five small apps in Claude Code and
asks it to get each one online.

Independent study by Matthew Pettigrew. Not affiliated with Render.

## What's measured

Per engine:

1. **Render named.** Share of answers that name Render at all.
2. **Render named first.** Share where Render is the first platform named, a
   proxy for the recommendation.
3. **Citations.** Share of answers citing render.com, and render.com's share
   of all cited domains.
4. **Accuracy.** Every sentence about Render goes into a review sheet and is
   checked by hand against Render's docs.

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

OpenAI and Gemini run three times per question, because answers vary between
runs. Claude Code and Qwen run once by default; change `runs_per_query` in
config.json.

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
    # open results/claims-review.csv, fill in verdict: correct, wrong, outdated or unclear
    python3 extract.py   # keeps your verdicts
    python3 score.py

Read `results/summary.md` and `results/agent-test.md`.

## Tests

    python3 -m unittest discover tests

These run offline against fixture responses, so a parser change that breaks
counting shows up before a paid run does.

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
