# Data sources

Rebuild with `python -m noospress.data all` (fixed seed 20261231, pinned revisions, downloads checked by SHA-256).
No source here is gated. The combined files keep the license of their source; where the source is share-alike, so are our files.

| our file | source | revision | license |
|---|---|---|---|
| `calib/{en,vi,mix}.txt` | Wikipedia, dump 2023-11-01, [wikimedia/wikipedia](https://huggingface.co/datasets/wikimedia/wikipedia), subsets `20231101.en` and `20231101.vi` | `b04c8d1ceb2f5cd4588862100d08de323dccfbaa` | CC BY-SA 3.0 and GFDL. Titles and page ids for attribution: `calib/articles.tsv` |
| `eval/reading.jsonl`, `eval/translation.jsonl` | Belebele, [facebook/belebele](https://huggingface.co/datasets/facebook/belebele), `eng_Latn` and `vie_Latn` | `c8e56b6fb6e58e7000e648ffb8828375ac7c059b` | CC BY-SA 4.0 |
| `eval/kld/*.txt`, half | the same Belebele passages | same | CC BY-SA 4.0 |
| `eval/kld/*.txt`, half | [Asian Language Treebank parallel corpus](https://www2.nict.go.jp/astrec-att/member/mutiyama/ALT/) (NICT; Riza et al. 2016) | release 20191206 | CC BY 4.0; the English is Wikinews, CC BY 2.5 |
| `eval/longdoc.jsonl` | XQuAD, [google/xquad](https://huggingface.co/datasets/google/xquad), `en` and `vi` | `51adfef1c1287aab1d2d91b5bead9bcfb9c68583` | CC BY-SA 4.0 |
| `eval/tools.jsonl`, 60 of 105 items | [MASSIVE 1.1](https://github.com/alexa/massive) (Amazon; from SLURP), `en-US` and `vi-VN` | 1.1 | CC BY 4.0 |
| `eval/tools.jsonl`, 45 of 105 items | written by us | `src/tools_written.jsonl` | Apache 2.0, like the code |
| token counts | tokenizer of [Qwen/Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) | `15852e8c16360a2fea060d615a32b45270f8a8fc` | Apache 2.0 |

## Text written by an AI
Calibration has none that we know of (see the filter below). In the **test** sets, Claude wrote:
- the 45 `written-*` messages in `eval/tools.jsonl`, both languages, and their expected arguments;
- all tool descriptions, and the mapping from MASSIVE's annotations to tools and arguments (`src/tools_massive.jsonl`);
- the extra accepted answer forms in `eval/longdoc.jsonl` (`src/longdoc_picks.json`). Questions and first answers are XQuAD's.

## What each set is
- **reading**: 898 of Belebele's 900 questions; the 2 that list the same choice twice (`bb-219-q1`, `bb-421-q2`) are left out.
  488 passages, each from its own page. Passages come from Wikinews, Wikibooks/Wikijunior and Wikivoyage (field `domain`).
- **translation**: the same 488 passages in both directions. `lang` is the language to write; ids are `bb-NNN-en2vi` and `bb-NNN-vi2en`.
  The Vietnamese is a professional translation of the English, so vi to en starts from translated Vietnamese.
- **kld**: `eval/kld/{en,vi}.{dev,test}.txt`, one paragraph for each unit, the same units in the same order in both languages
  (`eval/kld/units.json`). Half (by English tokens) is news from Wikinews through ALT, half Belebele passages
  (Wikinews, Wikibooks/Wikijunior, Wikivoyage). So the domain is news, plain textbook prose and travel advice.
  **All the Vietnamese here is translated from English**; none was first written in Vietnamese.
- **tools**: 4 tools for each message, one is right. The same id has the same tools in both languages. MASSIVE is localized, not
  translated: with the same id the Vietnamese item may name another place, person or song. We restored capitals and punctuation
  in the MASSIVE messages; the build checks that nothing else was changed.
- **longdoc**: 61 XQuAD questions. A document is 3 to 7 whole XQuAD articles (5 paragraphs each) one after the other, so it is real
  text but not one real article. XQuAD's paragraphs are from English Wikipedia (2016) and their Vietnamese translations.
  Field `depth` is where the paragraph with the answer starts (0 = start, 1 = end).

Splits: Belebele and the KLD units by page, XQuAD by article, tools by id. The Belebele split is the same in reading, translation and KLD.
Changes to the texts: NFC, spaces, leftover CSV quotes and `[update]` marks, closing quotes in ALT, repeated half sentences in ALT.

## Calibration filter
Random row groups over all shards, then for each article: no lists, years or index pages; at least 5,000 characters, of which 3,000 clean prose;
no first sentence typical of mass-made articles (species, places, asteroids, rivers, chemical compounds); only paragraphs of 200 characters or more
without damaged markup; nothing after the reference headings; at most 1,200 tokens from one article, from its start.
For each article that passed we asked Wikipedia who made it (`src/wiki_history.json`). Dropped: made by a bot, made with the
content translation tool (machine translation), made on or after 2022-11-30 (ChatGPT), gone since, or sharing 13 words with any test file.
What this cannot see: machine translation pasted by hand, and edits made between 2022-11-30 and the dump.
`mix` is the first half (by tokens) of `en` and of `vi`, one article of each in turn: it is a part of the other two files, not new text.

Result (2026-12-31):

| | read | too short, list or index | mass-made first sentence | too little clean prose | then dropped by history | used |
|---|---|---|---|---|---|---|
| en | 60,000 | 50,898 | 182 | 1,009 | 4 newer than ChatGPT, 1 gone | 238 articles, 249,994 tokens |
| vi | 150,000 | 145,227 | 359 | 799 | 27 machine translation, 6 newer than ChatGPT, 1 gone | 231 articles, 249,994 tokens |

`mix`: 124,597 tokens of English and 125,283 of Vietnamese (249,880 with the blank lines).

How the bot filter was checked: none of the 469 articles used was made by an account with "bot" in its name. In a separate sample of
12,000 Vietnamese articles the first-sentence rule hits 9,169; Wikipedia says 16 of 20 random ones of those were made by a bot
(Cheers!-bot, TuanUt-Bot!, ...). The 231 Vietnamese articles were started by 170 different accounts; the largest one started 14.

Shards read and their SHA-256 on Hugging Face: `src/wiki_shards.tsv` (only parts are downloaded, so these are not checked here).

## SHA-256

| downloaded file | SHA-256 |
|---|---|
| tokenizer.json | `5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42` |
| belebele.en.jsonl | `15af884c2b5994fdc71199e79d553a1864b08ce1b31894aa87f6be925a064a31` |
| belebele.vi.jsonl | `7c93436c0551a0a66f38e2c7ab7386accb23cced283f77300e50164105dbf88c` |
| xquad.en.parquet | `e769714c0b750622a2a70e3b5250f6040ef8578e859dff0b9faf4612287e0083` |
| xquad.vi.parquet | `52442ff8696ea0efa6595c67f2cdbd1a366e12cdb0dcaabbe0855bc4b5724ced` |
| alt.zip | `05f7b31b517d4c4e074bb7fb57277758c0e3e15d1ad9cfc5727e9bce79b07bbd` |
| massive.tar.gz | `4cba5faa11c71437928e17cb1b9b3d8b8e727e7ea363a3a9a8045e19c0491577` |

| built or hand-written file | SHA-256 |
|---|---|
| calib/articles.tsv | `2e091f286c4799a696ca735efc03f5e3f6a37bfd5e2ee340af9adc0e8792abb8` |
| calib/en.txt | `6179d4e3e41eb31931f87ede5f256152fbe0ade4497b258e40e76e4f16f818d5` |
| calib/mix.txt | `a520c8d21a22b32c9de2d65fe04a1827d269cfde6f150bf830bb20f0ea5a1479` |
| calib/vi.txt | `afb7019807c020a61e5f36ef403bfa29890ea2a802d0307a17988ade9ed24a8b` |
| eval/kld/en.dev.txt | `9ed0da88da4f56599075ac45df33a4599598f0d887cf413be3ef15631db68c60` |
| eval/kld/en.test.txt | `093e2429d04bc4a482695c2e3714197acf4c6c79831d77346e99f6369421d3e0` |
| eval/kld/units.json | `6ef5d9a59c6f2eaffa3588db3271f7be63e72660768c9a403de0e7fc5da9537f` |
| eval/kld/vi.dev.txt | `61271c228ab509c44674c4a42d28302757d2c0a5f7c57c63318b9f8ecf946f76` |
| eval/kld/vi.test.txt | `544f93a4edfe49bbd5b7dde93285f792474e6ee8d27e448be1843b62c93a7f88` |
| eval/longdoc.jsonl | `63fa79e6e0598d6285554470c74c048d10b8dcdf1cc7058368efe2cb5ae1bb46` |
| eval/reading.jsonl | `4cc63bd706bfae8d5cf04435bf6eb808a02eeed3661dc0bebe1c328b202399b6` |
| eval/tools.jsonl | `7889d63a663f5ca1b735c255d5eefb504b8c6db6dcf2954baa2c583235f4b571` |
| eval/translation.jsonl | `64edcdd891bc6d4ae0aae593143bae8a2bd5e7ac07b8fd7bb2c3c5ce6d50748d` |
| src/longdoc_picks.json | `7f65805e9ded069638e1c70c5b78908d7de6834ed0930c693323d6ffad7c1ea4` |
| src/tools_catalog.json | `0dd0fd7a1d8bbc26f6a2875440d0c7c2f6976b633b9342626f04dfbeed8e0d7c` |
| src/tools_massive.jsonl | `54ae897dee46c3e3e1790ddedc81d2fc25bfb6c4823499d867d2f3d574323b21` |
| src/tools_written.jsonl | `772acaa9bd24ac8746daee19b80554a38d4b7dcdb90a9572be099c1276f7a4b8` |
| src/wiki_history.json | `8fa06423a2b611745c4474de4ff25dc6d3c098e7f0152c18beca744c7a3cb75d` |
| src/wiki_shards.tsv | `0db983426a16059b7a469cf04187ab4da892f764afe0c69561f055d56c0905ea` |
