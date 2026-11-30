# Does "named first" mean "recommended"?

A hand check of 40 answers, drawn at random (seed 2026), 10 per engine, all
from questions that don't name Render. Each answer was read and its pick
recorded, after the fix that skips platforms named in the question.

| Result | Answers |
|---|---|
| Made one clear pick (or a tie with the first-named platform listed first) | 22 |
| First-named platform was that pick | 20 |
| Made no single pick: a how-to guide, or a plain list of options | 18 |

So when an answer recommends something, "named first" almost always catches
it. When it doesn't recommend anything, "named first" only records which
platform happened to come up first. That's why "Render named" is the
headline measure and "named first" is reported second, with this caveat.

## The two misses

- q33, Claude Code: "AWS" came first because the answer listed "AWS SQS +
  Lambda" as a queue option. It made no hosting pick.
- q06, OpenAI: "Azure" came first from "Azure Queue Storage". No hosting pick.

Both were mentions of cloud services that aren't hosting. extract.py now
skips the common ones (AWS SQS, S3, SNS and similar; Azure Queue Storage,
Service Bus, Key Vault and similar). Re-running this check after that fix
would likely move both answers into the "no single pick" group.

## Other things the sample turned up

- q18, Claude Code answered about its own background tasks rather than
  hosting. Running headless, it read the question as being about the session.
- q36, Claude Code said it didn't know OpenClaw.
- q21, Claude Code said its view was "as of mid-2025". It mostly answered
  from training data rather than searching.

All three answers are kept in the data and counted as written, and the
write-up names them.
