# Russian cognates (`russian.ru_cognate`)

Fills `russian.ru_cognate` with Russian words that share their origin with a Pāḷi word **and look like it**
(issue #10, sasanarakkha/dpd-db-sbs).

Only hand-picked words are written. They are listed in `shared_data/ru_cognate/words.tsv` and each one was
approved by the owner. The other scripts and the ledger are the record of the research that led to the list.

## Rules for a word

A word is accepted only if its meaning is similar **and** a reader who knows no etymology sees the likeness.
True but invisible cognates are rejected (ahaṃ – я), and so are Russian words that readers do not know or
would misread. Loans (`карма`, `будда`) and sound-alikes are not cognates.

The Pāḷi word must also be:

1. the plain dictionary word: no case form, past form or participle of another word (catu, not catubbhi);
2. without a prefix (dāna, not anuppadāna);
3. not derived from a clearer word (bhāyati, not bhīrutā);
4. matched by the same kind of Russian word: verb to verb, noun to noun (dhūma дым, dhūmāyati дымить).

Value format: Russian words only, lower case, separated by `, `, no stress marks, `ё` kept.

## Add a word

1. Add a line to `shared_data/ru_cognate/words.tsv`: `id`, `lemma_1`, `ru_cognate`, separated by tabs.
2. Back up: `uv run python db/backup_tsv/backup_dps.py`
3. Dry run: `uv run python scripts/ru_cognate/ru_cognate_write.py`
4. Write: `uv run python scripts/ru_cognate/ru_cognate_write.py --apply`
5. Back up again.

The writer stops before any write if a value is not Cyrillic, an id is listed twice or `lemma_1` does not
match the database. It skips headwords without a `russian` row and never overwrites a value: it lists the ids whose database value differs from the list. Each write is
logged in `shared_data/ru_cognate/undo.tsv` (`id`, `old`, `new`).

To change or remove a value that is already in the database, correct it with the `/edit-db` skill and change
`words.tsv` to match.

## The research ledger

`shared_data/ru_cognate/ledger.tsv` has one row per root or word family. It no longer decides what is written.

Columns: `unit_type`, `unit_key`, `pali_meaning`, `sanskrit`, `headword_count`, `en_cognate`, `pie_root`,
`pie_id` (unused, always empty), `ru_candidates`, `source`, `method` (`join`, `agent` or `manual`),
`confidence`, `status`, `verifier_verdict`, `verifier_note`, `ru_flagged`, `ru_final`, `decision`.

| Status | Meaning |
|---|---|
| `pending` | no candidates yet |
| `proposed` | candidates from the Wiktionary join or the AI, not verified |
| `verified` | the verifier kept at least one word |
| `disputed` | the verifier kept no word |
| `none` | no Russian cognate |

In `ru_final`, `non` or an empty cell means "no Russian word".

`sheet_snapshot.csv` is the sheet from the issue, used only to evaluate results.

## How the ledger was built

Only needed to repeat the research. The join refuses to run while `ledger.tsv` exists.

Download the Wiktionary dumps (the Russian one is about 1 GB) and delete them after the join:

```bash
mkdir -p temp/ru_cognate
curl -L -o temp/ru_cognate/Sanskrit.jsonl https://kaikki.org/dictionary/Sanskrit/kaikki.org-dictionary-Sanskrit.jsonl
curl -L -o temp/ru_cognate/Pali.jsonl https://kaikki.org/dictionary/Pali/kaikki.org-dictionary-Pali.jsonl
curl -L -o temp/ru_cognate/ProtoSlavic.jsonl https://kaikki.org/dictionary/Proto-Slavic/kaikki.org-dictionary-ProtoSlavic.jsonl
curl -L -o temp/ru_cognate/Russian.jsonl https://kaikki.org/dictionary/Russian/kaikki.org-dictionary-Russian.jsonl
```

```bash
uv run python scripts/ru_cognate/ru_cognate_ledger.py --dumps temp/ru_cognate
uv run python scripts/ru_cognate/ru_cognate_ai.py propose
uv run python scripts/ru_cognate/ru_cognate_ai.py verify --no-thinking --passes 2 --batch-size 5
```

The AI runs refuse DeepSeek peak hours unless `--allow-peak` is given, and save the ledger after every batch.
