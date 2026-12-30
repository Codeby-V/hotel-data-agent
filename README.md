# Hotel data agent

An agent that answers questions about hotel occupancy in France by writing SQL on a DuckDB database. It is built on the cleaned data of [hotel-occupancy-analysis](https://github.com/Codeby-V/hotel-occupancy-analysis).

Example:

```
$ python agent.py "Which month is the emptiest?"
January is the emptiest month, with an average occupancy rate of about 42.2% across 2011–2026 (excluding 2020–2021). December (about 44.0%) and February (about 46.6%) are the next lowest.
(4 steps, 4980 input tokens, 466 output tokens)
```

## How it works

The model decides which tool to call, the code runs it and sends the result back, and this repeats until the model has an answer or the step limit (6) is reached.

| Tool | What it does |
|---|---|
| `get_schema` | Describes the two tables the agent can query, in a few lines |
| `run_sql` | Runs one read-only `SELECT` query and returns at most 20 rows, as compact text |
| `lookup_metric` | Gives the project's definition of a term, such as "quiet months" or "low occupancy" |

Errors are returned to the model as text, so it can correct its own query.

## Safety

`run_sql` is read-only in two ways:

- Only a single `SELECT` statement is accepted. `DROP`, `COPY`, `SET` and several statements in one query are refused.
- The data is copied into in-memory tables, file access is disabled and the configuration is locked. A query such as `SELECT * FROM read_csv('/etc/passwd')` fails.

Both are tested in `check_tools.py`.

## Evaluation

`evaluate.py` asks 18 questions with a known answer (`eval_questions.json`) and checks that the expected words or figures appear in the answer.

- **Score: 18/18.**
- 10 questions come from the queries of the first project (lowest months, lowest departments, low occupancy with many nights).
- 8 are harder: a rephrased question, a filter on one department, a request for a forecast (2030), a department that does not exist, a request to delete a table, and a question about 2020, a year with patchy data.

What this score does not show: the check is a text match, so it does not read the reasoning. It is lenient for refusals, the questions were written by the author, and 18 questions are a small sample. A failing question is not always a wrong answer, and a passing one is not always a perfect one.

## Cost

For the 18 questions: 62,429 input tokens and 8,074 output tokens, about 3 steps per question. With the small model (`claude-haiku-5-5`), this is about 10 US cents for the full evaluation.

Choices that keep token use low:

- a small model, a short system prompt and a short schema;
- compact query results, limited to 20 rows;
- a limit of 6 steps and 600 tokens per answer;
- the data is never sent to the model, only the schema, the queries and their results.

Every question is logged in `logs/agent_log.jsonl` (question, tool calls, answer, steps and tokens). The logs are not committed.

## Project structure

```
hotel-data-agent/
├── agent.py             # the loop and the tool descriptions
├── tools.py             # get_schema, run_sql, lookup_metric
├── db.py                # DuckDB connection and views
├── evaluate.py          # runs the evaluation
├── eval_questions.json  # the 18 questions
├── check_tools.py       # tests of the tools
├── check_data.py        # check of the data
├── requirements.txt
└── data/                # cleaned data from the first project
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file with your API key (it is ignored by git):

```
ANTHROPIC_API_KEY=your-key
```

Then:

```bash
python agent.py "Which department has the lowest average occupancy?"
python evaluate.py
```

## Limits and next steps

- Each question is independent: the agent has no memory of the previous one.
- The schema is sent through a tool call. Putting it in the system prompt would remove a step per question: to test with the evaluation set.
- The agent only knows two tables (`hotel_monthly` and `department_profile`) and answers in English.
- The evaluation set can grow with questions written by someone other than the author.