# Safety notes — please read before using your own data

This tool sends a **summary of your data schema and a small result set** to
OpenAI's API on every question. The full dataset stays on the Replit server,
but the columns, column types, a few sample rows, and any result the agent
computes do cross the internet to OpenAI.

That has consequences. Below is what you should and should not put through
this minimum viable version.

---

## Do not put these through this tool

- **Personally identifying information (PII)** you don't have permission to
  share with a third-party AI provider — full names + addresses + giving
  history, for example, is a dataset most donors did not consent to being
  sent to OpenAI.
- **Social Security numbers, tax IDs, or bank/account numbers.** Ever.
- **Protected health information (HIPAA).** Do not put medical data, mental
  health records, or clinical information through this tool.
- **Student records protected by FERPA** (grades, discipline records, IEPs,
  etc.).
- **Information covered by an NDA or grant confidentiality clause.**
- **Case notes, client services records, or legal matters.**

If any of the above applies, talk to us before building further.

---

## What's fine to put through this

- **Aggregated or de-identified data.** Totals by program, counts by city,
  averages by fiscal year.
- **Grant tracking data** that is not confidential.
- **Public-facing financial data** (things that would end up in your 990).
- **Synthetic or sample data** — like the CSVs included in this template.
- **Your own board-reportable metrics** that you would be comfortable
  sharing with a consultant.

When in doubt: ask, "Would I be comfortable pasting this into an email to
an outside consultant?" If yes, it's probably fine for this tool. If no, it
is not.

---

## How OpenAI handles data from the API

This matters, and it differs from ChatGPT:

- **API requests (what this tool uses) are not used to train OpenAI's
  models by default.** That is OpenAI's stated policy for the paid API.
- **ChatGPT (the consumer product) is different.** Do not confuse the two.
  This tool talks to the API, not to ChatGPT.
- **OpenAI still retains API data temporarily** for abuse monitoring
  (typically up to 30 days) unless you have a Zero Data Retention agreement.
- **The data still leaves your environment.** "Not used for training" is
  not the same as "never seen."

You can read OpenAI's current [API data usage policy](https://openai.com/policies/api-data-usage-policies)
directly. Policies change; check it before making commitments to a funder
or client.

---

## When to switch to something stricter

If the data you want to analyze is sensitive enough that you wouldn't want
it leaving your environment at all, you should graduate off this minimum
version. Your options, roughly in order of effort:

1. **Azure OpenAI Service.** Same models, enterprise contract terms, Zero
   Data Retention available, data residency controls. Best option for most
   nonprofits that want OpenAI-quality with tighter handling.
2. **A private deployment of an open-weights model** (Llama 3, Qwen,
   Mistral) running on your own infrastructure. No data ever leaves. Harder
   to set up and the models are a notch below frontier.
3. **A local-only tool** (LM Studio, Ollama) on a single laptop for
   exploratory work where the data genuinely cannot move.

If you're trying to figure out which is right, we help nonprofits with this
all the time. Email us.

---

## Practical guardrails built into this template

- We only send **column names, types, row counts, and 3 sample rows per
  table** to the model — not the entire dataset.
- We only send **the first 20 rows of any result** back for explanation —
  large results are truncated.
- The generated code runs in a **narrow sandbox**: no file I/O, no network
  calls, no imports, no `os` or `sys` access, and a deliberately minimal
  Python builtin surface.
- The `print()` built-in is stubbed so generated code can't silently leak
  data to logs.

These are sensible defaults, not a formal security claim. They exist to
make "I ran the sample tutorial" safe. They are not a substitute for a real
data-handling review when you point this at real data.

---

## If something goes wrong

- **Agent returned weird numbers.** Type `/code` at the prompt to see the
  query it ran. Most weird answers are a column-misreading problem, and
  looking at the code makes it obvious.
- **Agent gave a privacy answer you didn't expect.** Stop, remove whatever
  you just loaded, and rotate your API key. Then come back and rethink the
  data-handling plan before retrying.
- **Something truly unexpected.** Open an issue in this repo or email us.
  We'd rather know.

---

*Safety reviews are not scary — they are how nonprofits keep their
communities' trust. If you want one, ask.*
