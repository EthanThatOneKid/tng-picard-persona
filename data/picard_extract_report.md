# Picard Persona Extract Report

- Source corpus: `/home/workspace/code/github.com/EthanThatOneKid/tng-picard-persona/data/raw/dialogue.jsonl`
- Source dialogue rows: 59750
- Picard speaker lines in source corpus: 12120
- Extracted Picard persona examples: 12120
- Counterexamples: 22656

## Source mix

| Source speaker | Count |
|---|---:|
| JEAN LUC | 3 |
| JEAN-LUC | 27 |
| PICARD | 11969 |
| PICARD 2 | 64 |
| PICARD JR | 57 |

## Examples by season

| Season | Examples |
|---|---:|
| 1 | 2353 |
| 2 | 1602 |
| 3 | 1848 |
| 4 | 1773 |
| 5 | 1628 |
| 6 | 1321 |
| 7 | 1595 |

## Sample assistant lines

- You will agree, Data, that Starfleet's orders are difficult?
- As simple as that.
- It's hardly simple, Data, to negotiate a friendly agreement for Starfleet to use the base while at the same time snoop around finding how and why the life form there built it.
- Data, how can you be programmed as a virtual encyclopedia of human information without knowing a simple word like snoop?
- It means to spy, to sneak.

## Notes

- The extractor keeps only Picard lines with preceding non-Picard context.
- Counterexamples are near-miss context lines from the surrounding dialogue.
- Alternate speaker labels like `JEAN-LUC` are normalized into the Picard persona set.
