# Step 1 contract (fixed on 2026-12-31, before any result)

Question: at the same file size, does Qwen3.5-2B keep more quality in Vietnamese when the
importance matrix comes from Vietnamese or mixed text, compared with Unsloth's public files?

## Pins
- llama.cpp release `b13846`. Model source: `unsloth/Qwen3.5-2B-GGUF` at `f6d5376be1edb4d416d56da11e5397a961aca8ae`.
- Reference: `Qwen3.5-2B-BF16.gguf`. Text only, no mmproj. Every download is checked by SHA-256.

## Builds (sizes in MB = 10^6 bytes; ours must never be larger than the target)
| point | target | Unsloth file at this point |
|---|---|---|
| s768 | 768 | UD-IQ2_XXS |
| s860 | 860 | UD-IQ2_M |
| s932 | 932 | UD-IQ3_XXS |
| s1024 | 1024 | Q3_K_S (1031) |

Each point is built with 4 matrices: `en`, `vi`, `mix` (half and half by tokens) and `unsloth`
(their published matrix, a control that separates the matrix from the recipe). Same recipe for all 4.
Also measured: Unsloth Q4_K_M (1281 MB), the "usual 4-bit". Build id: `s860-vi`, `unsloth-UD-IQ2_M`, `bf16`.

## Data (`data/`, JSONL, UTF-8, every item has `id`, `lang`, `split`)
- `calib/{en,vi,mix}.txt`: Wikipedia only, same token budget for each. Never text written by an AI.
- `eval/kld/{en,vi}.txt`: NOT Wikipedia encyclopedia text (that would favour our own calibration).
- `eval/reading.jsonl` (Belebele), `eval/translation.jsonl`, `eval/tools.jsonl`, `eval/longdoc.jsonl`.
- `split` is `dev` or `test`, by passage, so that no passage is in both. No overlap with calibration (13-word shingles).
- Fields: reading `passage, question, choices[4], answer(0-3)`; translation `source_lang, source, reference`;
  tools `messages, tools, expected{name, arguments}`; longdoc `document, question, answers[]`.
- en and vi items are parallel wherever the source allows it. `data/SOURCES.md` lists source, revision, license, SHA-256.

## Results
- One file for each build: `results/raw/<build id>.jsonl`, one line per item: `{build, task, lang, split, id, score, output}`;
  for KLD one line per text block with the mean KLD of the block as `score`.
- Greedy decoding, thinking off, same prompts and context for every build.

## Decision rule
1. The matrix (`en`/`vi`/`mix`) for each point is picked on `dev` only. Claims come from `test` only.
2. Primary: mean KLD against BF16 on Vietnamese `test`, paired by block, bootstrap 95% interval.
   Win = our interval is fully below Unsloth's file at the same point.
3. Guard: English KLD not worse (upper end of the interval at most 2% above Unsloth's), and no task in either
   language significantly worse than Unsloth's.
4. Go on if there is a win with the guard at 2 or more of the 4 points. Otherwise stop and report.
5. The promise (at least 20% lighter than Q4_K_M, at most 1 point lost per language) is checked at s1024 and
   reported with its interval, also when it fails. All builds are reported, not only the good ones.

## Working rules
- This laptop has about 1 GB of free memory. Nothing that loads a model above 300 MB runs here; those jobs go to Kaggle.
  Anything above 500 MB of memory runs through `flock ~/noospress/.heavy.lock`. Temporary files: `~/noospress/.work/tmp` (/tmp is small).
- Never stop programs you did not start. Kaggle notebooks and datasets are private.
- Do not publish, rent, pay, accept terms of gated data, or commit. Do not print credentials.
- No numbers that were not measured. A failed run is reported as failed.

## Addition of 2026-12-31, before any result: weak machines
The user's target is machines with few resources (no GPU, 4 to 8 GB of memory). For every build also record, on CPU
only with 4 threads: prompt speed, generation speed (`llama-bench`) and peak memory, next to Unsloth's file at the same
point and Q4_K_M, with the CPU model. This is reported and does not change the decision rule.

## Clarifications of 2026-12-31, before any result
- Rule 1: the matrix picked on `dev` is the one with the lowest Vietnamese KLD among those whose English `dev` KLD is at
  most 2% above that of Unsloth's file at the point; if none is, the one with the lowest Vietnamese KLD.
- Rule 3: the task comparisons are not corrected for their number. Chance alone can fail a point; the stricter reading stays.
- Rule 5: the loss is measured against Q4_K_M (BF16 is shown beside it), as the plain mean of the four tasks. With 40 longdoc
  and 70 tools items per language the interval is wide, so "not shown" is a likely and honest outcome.
- KLD texts are `eval/kld/{en,vi}.{dev,test}.txt`; the first 40 dev and 80 test blocks of each are used.
- Known limits of the data, written before any result: the Vietnamese KLD text is translated from English, so a win speaks
  about translated Vietnamese; longdoc comes from Wikipedia articles, like our calibration, so a gain there proves little;
  45 of the 105 tool items for each language were written by an AI (tests only, never calibration).
- Pilot: `bf16`, `unsloth-Q4_K_M` and `s860-mix` run first, to check the machinery. Their scores are not used to change
  the recipe, the data or the rule, and they count as final results if nothing in the machinery has to be changed.
