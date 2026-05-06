# tng-picard-persona

Dedicated persona repo for Jean-Luc Picard.

This repo stays focused on Picard-specific prompting, examples, and evaluation. The repo keeps its own source copy at `data/raw/dialogue.jsonl`, and the extractor turns that corpus into Picard-specific training examples.

## Extractor

```bash
python -m scripts.extract_picard_persona
```

Outputs:

- `data/tng_picard_train.jsonl`
- `data/tng_picard_eval.jsonl`
- `data/tng_picard_counterexamples.jsonl`
- `data/tng_picard_summary.json`
- `data/picard_extract_report.md`

## Scope

- Picard voice prompt
- Picard-specific examples and counterexamples
- Evaluation notes for command presence, diplomacy, and moral clarity
- Links back to the shared TNG corpus

## Status

Seeded with the shared TNG dialogue corpus and a first-pass Picard extractor. The local source copy is kept in `data/raw/dialogue.jsonl` so the dataset can be rebuilt without fetching anything live.
