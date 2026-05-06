from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


REPO_DIR = Path(__file__).resolve().parents[1]
SOURCE_DIALOGUE = REPO_DIR / "data" / "raw" / "dialogue.jsonl"
OUTPUT_DIR = REPO_DIR / "data"
OUTPUT_TRAIN = OUTPUT_DIR / "tng_picard_train.jsonl"
OUTPUT_EVAL = OUTPUT_DIR / "tng_picard_eval.jsonl"
OUTPUT_COUNTEREXAMPLES = OUTPUT_DIR / "tng_picard_counterexamples.jsonl"
OUTPUT_SUMMARY = OUTPUT_DIR / "tng_picard_summary.json"
OUTPUT_REPORT = OUTPUT_DIR / "picard_extract_report.md"

PERSONA_SYSTEM = (
    "Respond as Jean-Luc Picard from Star Trek: The Next Generation. "
    "Speak with measured authority, diplomacy, and moral clarity. "
    "Keep emotional language restrained, but do not sound detached or robotic. "
    "Lead with a direct answer and expand only when context is useful."
)

PICARD_SOURCE_SPEAKERS = {"PICARD", "JEAN LUC", "JEAN-LUC", "PICARD 2", "PICARD JR"}


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(f"Missing source corpus: {path}")
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows)
        + ("\n" if rows else ""),
        encoding="utf-8",
    )


def stable_id(*parts: object) -> str:
    payload = "|".join(str(part) for part in parts)
    return hashlib.sha256(payload.encode()).hexdigest()[:12]


def build_context(rows: list[dict], index: int, context_lines: int) -> list[dict]:
    context: list[dict] = []
    episode = rows[index].get("episode", "")
    scene = rows[index].get("scene", "")

    cursor = index - 1
    while cursor >= 0 and len(context) < context_lines:
        row = rows[cursor]
        if row.get("episode") != episode:
            break
        if row["speaker"].upper() in PICARD_SOURCE_SPEAKERS:
            cursor -= 1
            continue
        if scene and row.get("scene", "") not in ("", scene):
            cursor -= 1
            continue
        context.append(row)
        cursor -= 1

    context.reverse()
    return context


def is_picard_speaker(speaker: str) -> bool:
    return speaker.upper() in PICARD_SOURCE_SPEAKERS


def build_examples(
    dialogue: list[dict],
    context_lines: int,
    eval_every: int,
) -> tuple[list[dict], list[dict], list[dict], dict]:
    episodes: dict[str, list[dict]] = defaultdict(list)
    for row in dialogue:
        episodes[row["episode"]].append(row)

    train_rows: list[dict] = []
    eval_rows: list[dict] = []
    counterexamples: list[dict] = []
    picard_count = 0

    for episode, rows in episodes.items():
        rows.sort(key=lambda row: row["line_num"])
        for index, row in enumerate(rows):
            if not is_picard_speaker(row["speaker"]):
                continue

            picard_count += 1
            context_rows = build_context(rows, index, context_lines)
            context_text = "\n".join(f"{item['speaker']}: {item['text']}" for item in context_rows)
            source_speaker = row["speaker"].upper()
            record = {
                "id": stable_id(episode, row["line_num"], row["text"]),
                "messages": [
                    {"role": "system", "content": PERSONA_SYSTEM},
                    {"role": "user", "content": context_text or "Please respond as Picard."},
                    {"role": "assistant", "content": row["text"]},
                ],
                "metadata": {
                    "speaker": "PICARD",
                    "source_speaker": source_speaker,
                    "episode": row["episode"],
                    "season": row["season"],
                    "line_num": row["line_num"],
                    "source_id": row["id"],
                },
            }

            target = eval_rows if eval_every > 0 and picard_count % eval_every == 0 else train_rows
            target.append(record)

            for item in context_rows:
                counterexamples.append(
                    {
                        "id": stable_id("counter", episode, item["line_num"], item["speaker"], item["text"]),
                        "speaker": item["speaker"],
                        "episode": item["episode"],
                        "season": item.get("season", 0),
                        "scene": item.get("scene", ""),
                        "line_num": item["line_num"],
                        "text": item["text"],
                        "context": context_text,
                        "reason": "near-miss line from surrounding Picard context",
                    }
                )

    summary = {
        "source_rows": len(dialogue),
        "picard_rows": picard_count,
        "train_rows": len(train_rows),
        "eval_rows": len(eval_rows),
        "counterexamples": len(counterexamples),
    }
    return train_rows, eval_rows, counterexamples, summary


def build_report(
    train_rows: list[dict],
    eval_rows: list[dict],
    counterexamples: list[dict],
    dialogue: list[dict],
    summary: dict,
) -> str:
    source_mix = Counter(row["metadata"]["source_speaker"] for row in train_rows + eval_rows)
    by_season = Counter(row["metadata"]["season"] for row in train_rows + eval_rows)
    samples = [row["messages"][2]["content"] for row in (train_rows + eval_rows)[:5]]
    source_picard_lines = sum(1 for row in dialogue if is_picard_speaker(row["speaker"]))
    return "\n".join(
        [
            "# Picard Persona Extract Report",
            "",
            f"- Source corpus: `{SOURCE_DIALOGUE}`",
            f"- Source dialogue rows: {summary['source_rows']}",
            f"- Picard speaker lines in source corpus: {source_picard_lines}",
            f"- Extracted Picard persona examples: {summary['train_rows'] + summary['eval_rows']}",
            f"- Counterexamples: {summary['counterexamples']}",
            "",
            "## Source mix",
            "",
            "| Source speaker | Count |",
            "|---|---:|",
            *[f"| {speaker} | {count} |" for speaker, count in sorted(source_mix.items())],
            "",
            "## Examples by season",
            "",
            "| Season | Examples |",
            "|---|---:|",
            *[f"| {season} | {count} |" for season, count in sorted(by_season.items())],
            "",
            "## Sample assistant lines",
            "",
            *[f"- {line}" for line in samples],
            "",
            "## Notes",
            "",
            "- The extractor keeps only Picard lines with preceding non-Picard context.",
            "- Counterexamples are near-miss context lines from the surrounding dialogue.",
            "- Alternate speaker labels like `JEAN-LUC` are normalized into the Picard persona set.",
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract a Picard persona corpus from the shared TNG dialogue export.")
    parser.add_argument("--source", type=Path, default=SOURCE_DIALOGUE, help="Path to the repo-local dialogue.jsonl file.")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR, help="Directory for the generated Picard persona artifacts.")
    parser.add_argument("--context-lines", type=int, default=2, help="Number of preceding non-Picard lines to include as prompt context.")
    parser.add_argument("--eval-every", type=int, default=10, help="Put every Nth Picard example into the eval split.")
    args = parser.parse_args()

    dialogue = read_jsonl(args.source)
    train_rows, eval_rows, counterexamples, summary = build_examples(
        dialogue,
        context_lines=args.context_lines,
        eval_every=args.eval_every,
    )

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(output_dir / "tng_picard_train.jsonl", train_rows)
    write_jsonl(output_dir / "tng_picard_eval.jsonl", eval_rows)
    write_jsonl(output_dir / "tng_picard_counterexamples.jsonl", counterexamples)
    OUTPUT_SUMMARY.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT_REPORT.write_text(
        build_report(train_rows, eval_rows, counterexamples, dialogue, summary) + "\n",
        encoding="utf-8",
    )

    print(f"Wrote {output_dir / 'tng_picard_train.jsonl'}")
    print(f"Wrote {output_dir / 'tng_picard_eval.jsonl'}")
    print(f"Wrote {output_dir / 'tng_picard_counterexamples.jsonl'}")
    print(f"Wrote {output_dir / 'tng_picard_summary.json'}")


if __name__ == "__main__":
    main()
