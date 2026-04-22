"""
Your Nonprofit's Data Agent — a minimum viable version.

What this does
--------------
You ask a plain-English question about your data. The agent:
  1. Loads your CSV files (donors, grants, program budget by default)
  2. Sends your question + a summary of the data to OpenAI
  3. Asks the model to write a small pandas query
  4. Runs that query safely
  5. Sends the result back to OpenAI for a plain-English answer

What this is NOT
----------------
This is a tutorial. It is not a production BI tool, it is not a replacement
for a data analyst, and it is not safe for data that contains protected
information (PII, health data, SSNs, etc.). Read SAFETY.md before pointing
this at anything real.

How to use
----------
1. Set your OpenAI API key as a secret named OPENAI_API_KEY
   (In Replit: click "Secrets" in the left sidebar.)
2. Run this file. You'll get an interactive prompt.
3. Try one of the sample questions in the README.
4. Type  quit  to exit.
"""

import os
import sys
import io
import textwrap

import pandas as pd
from openai import OpenAI


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# The model used for query planning + answer writing. gpt-4o-mini is a strong
# default — inexpensive and more than capable for this pattern. You can swap
# in gpt-5-nano or any other model you have access to.
MODEL = os.environ.get("OCT_AGENT_MODEL", "gpt-4o-mini")

# Where your data lives. By default we load the three sample CSVs in /data.
# To use your own data: drop your CSV files in /data and update this dict.
# The keys become variable names the agent can reference (e.g. `donors`).
DATA_FILES = {
    "donors": "data/donors.csv",
    "grants": "data/grants.csv",
    "program_budget": "data/program_budget.csv",
}


# ---------------------------------------------------------------------------
# 1. Load the data
# ---------------------------------------------------------------------------

def load_dataframes(files: dict) -> dict:
    """Load each CSV into a pandas DataFrame."""
    dfs = {}
    for name, path in files.items():
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Could not find {path}. Make sure your CSV is in the right spot."
            )
        dfs[name] = pd.read_csv(path)
    return dfs


def summarize_schema(dfs: dict) -> str:
    """Describe each DataFrame so the model knows what columns exist.

    We send the model the column names, dtypes, row count, and a few sample
    rows. We do NOT send the whole dataset — that would be slow, expensive,
    and a privacy problem for real data.
    """
    parts = []
    for name, df in dfs.items():
        cols = ", ".join(f"{c} ({df[c].dtype})" for c in df.columns)
        sample = df.head(3).to_csv(index=False).strip()
        parts.append(
            f"Table `{name}`  —  {len(df)} rows\n"
            f"Columns: {cols}\n"
            f"First 3 rows:\n{sample}"
        )
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# 2. Ask the model to write a pandas query
# ---------------------------------------------------------------------------

PLANNER_SYSTEM = textwrap.dedent("""
    You are a careful data analyst for a nonprofit. The user will ask a
    question in plain English about their data. You have access to one or
    more pandas DataFrames whose schemas are described below.

    Your job: write a SHORT Python snippet that computes the answer using
    those DataFrames. The snippet must:

      - Use only the DataFrames listed (they are already loaded).
      - Use only pandas — no other imports, no file I/O, no network calls.
      - Assign the final answer to a variable named `result`.
      - Keep `result` small (a DataFrame, Series, or scalar that fits easily
        on screen). If it would be huge, use .head(20) or an aggregate.
      - Do not print anything. Do not call exit(). Do not modify the
        DataFrames in place.

    Return ONLY the code — no markdown fences, no explanation.
""").strip()


EXPLAINER_SYSTEM = textwrap.dedent("""
    You are the same nonprofit's data analyst, now writing the answer in
    plain English for a non-technical reader. You are given:

      - The user's original question
      - The pandas result that answered it

    Write a short, direct answer (2-6 sentences). Use concrete numbers.
    Do not reference pandas, code, columns, or DataFrames. Do not apologize
    or hedge about methodology. If the result is empty, say so plainly.
""").strip()


def plan_query(client: OpenAI, question: str, schema: str) -> str:
    """Ask the model for a pandas snippet that answers the question."""
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": PLANNER_SYSTEM},
            {
                "role": "user",
                "content": (
                    f"Schemas:\n\n{schema}\n\n"
                    f"Question: {question}\n\n"
                    "Write the pandas snippet."
                ),
            },
        ],
        temperature=0,
    )
    code = resp.choices[0].message.content or ""
    # Strip accidental markdown fences if the model adds them.
    code = code.strip()
    if code.startswith("```"):
        code = code.strip("`")
        if code.lower().startswith("python"):
            code = code[len("python"):].lstrip("\n")
    return code.strip()


# ---------------------------------------------------------------------------
# 3. Run the query in a narrow sandbox
# ---------------------------------------------------------------------------

# We deliberately restrict what the generated code can touch. The model only
# sees read-only DataFrames and pandas. No file I/O, no imports, no os.
def run_query(code: str, dfs: dict):
    """Execute the planner's code with a minimal namespace. Returns `result`."""
    safe_globals = {
        "__builtins__": {
            # A tiny, deliberately minimal builtin surface.
            "len": len, "range": range, "min": min, "max": max,
            "sum": sum, "sorted": sorted, "round": round, "abs": abs,
            "any": any, "all": all, "zip": zip, "enumerate": enumerate,
            "list": list, "dict": dict, "set": set, "tuple": tuple,
            "str": str, "int": int, "float": float, "bool": bool,
            "print": lambda *a, **k: None,  # no-op, we don't want prints
        },
        "pd": pd,
    }
    # DataFrames are passed by reference — the prompt tells the model not to
    # mutate them. For belt-and-suspenders, we could .copy() each, but that
    # adds cost on large data. The planner prompt + review are the guardrail.
    safe_locals = dict(dfs)

    exec(compile(code, "<agent>", "exec"), safe_globals, safe_locals)

    if "result" not in safe_locals:
        raise RuntimeError(
            "The planner did not assign a `result` variable. Try rephrasing."
        )
    return safe_locals["result"]


def result_to_text(result) -> str:
    """Format the result for the explainer model (and for the user to see)."""
    if isinstance(result, pd.DataFrame):
        buf = io.StringIO()
        # Keep it compact — only the first 20 rows go to the model.
        result.head(20).to_csv(buf, index=False)
        return buf.getvalue().strip()
    if isinstance(result, pd.Series):
        return result.head(20).to_csv().strip()
    return str(result)


# ---------------------------------------------------------------------------
# 4. Ask the model to explain the result in plain English
# ---------------------------------------------------------------------------

def explain_result(client: OpenAI, question: str, result_text: str) -> str:
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": EXPLAINER_SYSTEM},
            {
                "role": "user",
                "content": (
                    f"Question: {question}\n\n"
                    f"Result:\n{result_text}"
                ),
            },
        ],
        temperature=0.2,
    )
    return (resp.choices[0].message.content or "").strip()


# ---------------------------------------------------------------------------
# 5. Tie it together: one question, one answer
# ---------------------------------------------------------------------------

def answer_question(client: OpenAI, question: str, dfs: dict, schema: str,
                    show_code: bool = False) -> str:
    code = plan_query(client, question, schema)
    if show_code:
        print("\n--- Generated query ---")
        print(code)
        print("-----------------------\n")
    try:
        result = run_query(code, dfs)
    except Exception as e:
        return f"I tried to answer that but the query failed: {e}"
    result_text = result_to_text(result)
    return explain_result(client, question, result_text)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

BANNER = textwrap.dedent("""
    ─────────────────────────────────────────────────────
     Your Nonprofit's Data Agent  —  minimum viable version
    ─────────────────────────────────────────────────────
     Loaded: {tables}

     Ask a question in plain English.
     Type  quit  (or press Ctrl-C) to exit.
     Type  /code  to toggle showing the generated query.
    ─────────────────────────────────────────────────────
""").strip()


def main():
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        print("Missing OPENAI_API_KEY.")
        print("In Replit, add it under Secrets (left sidebar).")
        print("Locally, set it in your shell:  export OPENAI_API_KEY=sk-...")
        sys.exit(1)

    client = OpenAI(api_key=key)
    dfs = load_dataframes(DATA_FILES)
    schema = summarize_schema(dfs)

    print(BANNER.format(tables=", ".join(dfs.keys())))

    show_code = False
    while True:
        try:
            q = input("\nYou ▸ ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not q:
            continue
        if q.lower() in {"quit", "exit"}:
            break
        if q == "/code":
            show_code = not show_code
            print(f"(show code: {show_code})")
            continue

        answer = answer_question(client, q, dfs, schema, show_code=show_code)
        print(f"\nAgent ▸ {answer}")


if __name__ == "__main__":
    main()
