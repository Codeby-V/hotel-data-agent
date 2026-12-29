import json
from datetime import datetime
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from tools import get_schema, lookup_metric, run_sql

load_dotenv()
client = anthropic.Anthropic()

MODEL = "claude-haiku-5-5"
MAX_STEPS = 6
MAX_TOKENS = 600
LOG_FILE = Path(__file__).parent / "logs" / "agent_log.jsonl"

SYSTEM = """You answer questions about hotel occupancy in France by querying a database.
Call get_schema if you do not know the columns. Call lookup_metric for terms such as 'quiet months' or 'low occupancy'.
Write one SELECT query at a time. If a query returns an error, fix it.
Answer in one or two sentences, using the figures from the results. Never invent figures."""

TOOLS = [
    {
        "name": "get_schema",
        "description": "Describe the tables and columns that can be queried.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "run_sql",
        "description": "Run one read-only SELECT query and return up to 20 rows.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "A single SQL SELECT query."}},
            "required": ["query"],
        },
    },
    {
        "name": "lookup_metric",
        "description": "Return the project's definition of a term, for example 'quiet months'.",
        "input_schema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "The term to look up."}},
            "required": ["name"],
        },
    },
]


def call_tool(name, tool_input):
    """Run the tool the model asked for and return its result as text."""
    try:
        if name == "get_schema":
            return get_schema()
        if name == "run_sql":
            return run_sql(tool_input["query"])
        if name == "lookup_metric":
            return lookup_metric(tool_input["name"])
    except (KeyError, TypeError) as error:
        return f"Error: bad arguments ({error})."
    return f"Error: unknown tool {name}."


def write_log(record):
    """Append one record, as a single JSON line, to the log file."""
    LOG_FILE.parent.mkdir(exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


def ask(question):
    """Answer one question, letting the model call tools until it has an answer."""
    messages = [{"role": "user", "content": question}]
    input_tokens = 0
    output_tokens = 0
    tool_calls = []

    for step in range(1, MAX_STEPS + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM,
            tools=TOOLS,
            messages=messages,
        )
        input_tokens += response.usage.input_tokens
        output_tokens += response.usage.output_tokens

        if response.stop_reason != "tool_use":
            answer = "".join(block.text for block in response.content if block.type == "text")
            break

        messages.append({"role": "assistant", "content": response.content})
        results = []
        for block in response.content:
            if block.type == "tool_use":
                if block.type == "tool_use":
                    output = call_tool(block.name, block.input)
                    tool_calls.append({"tool": block.name, "input": block.input, "output": output[:300]})
                    results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                })
        messages.append({"role": "user", "content": results})
    else:
        answer = "Stopped: step limit reached."

    result = {"answer": answer, "steps": step, "input_tokens": input_tokens, "output_tokens": output_tokens}
    write_log({
        "time": datetime.now().isoformat(timespec="seconds"),
        "model": MODEL,
        "question": question,
        "tool_calls": tool_calls,
        **result,
    })
    return result

if __name__ == "__main__":
    import sys

    result = ask(" ".join(sys.argv[1:]))
    print(result["answer"])
    print(f"({result['steps']} steps, {result['input_tokens']} input tokens, {result['output_tokens']} output tokens)")