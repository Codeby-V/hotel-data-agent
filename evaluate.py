import json
import unicodedata
from pathlib import Path

from agent import ask


def normalize(text):
    """Lowercase and remove accents, so 'Pyrénées' matches 'Pyrenees'."""
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def main():
    path = Path(__file__).parent / "eval_questions.json"
    questions = json.loads(path.read_text(encoding="utf-8"))

    passed = 0
    total_input = 0
    total_output = 0

    for item in questions:
        result = ask(item["question"])
        answer = normalize(result["answer"])
        expected = item.get("expected", [])
        expected_any = item.get("expected_any", [])
        ok = all(normalize(word) in answer for word in expected)
        if expected_any:
            ok = ok and any(normalize(word) in answer for word in expected_any)

        passed += ok
        total_input += result["input_tokens"]
        total_output += result["output_tokens"]

        print(f"{'PASS' if ok else 'FAIL'} | {result['steps']} steps | {item['question']}")
        if not ok:
            print("   expected:", expected, "| at least one of:", expected_any)
            print("   got:     ", result["answer"])

    print(f"\nScore: {passed}/{len(questions)}")
    print(f"Tokens: {total_input} input, {total_output} output")


if __name__ == "__main__":
    main()