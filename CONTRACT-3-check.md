# Step 3 contract: when is a smaller file still stable? (fixed on 2027-01-01, before any flaw was counted)

`noospress check ORIGINAL SMALLER` measures a smaller file against its original and gives one of three verdicts. This page fixes
what is counted and where the limits are.

**What was known when this was written:** the distances (KLD) and task scores of our 25 files of Qwen3.5-2B. So the limits for these
two are not blind. The flaws below had not been counted for any file; we had only seen single examples of loops in Unsloth's smallest files. The first
blind test of all limits is Qwen3.5-4B.

## What is counted, for each language, on the `test` half

1. **Broken answers.** The share of generated answers (translation, function calling, long documents) with at least one flaw, minus the same share of the original:
   - *empty*: no letter or digit in the answer;
   - *loop*: the end of the answer is the same piece of text at least 3 times in a row, over at least 60 characters (digits count as equal);
   - *endless*: the answer was cut at the token limit, without a loop;
   - *language*: a translation that is not in the language asked for, or letters of a script that is neither in the question nor Latin;
   - *format*: a tool call that cannot be read, or that names a tool that does not exist.
2. **Distance:** the mean KLD to the original.
3. **Points lost:** the mean of the four tasks, original minus smaller file. A task where the original itself scores below 30 says
   nothing about the smaller file (for example a model with another format for tool calls) and is left out, and the report says so.

## Verdict

| | broken answers, points above the original | distance (KLD) | points lost |
|---|---|---|---|
| **good** | at most 1 | at most 0.06 | at most 3 |
| **careful** | at most 5 | at most 0.25 | at most 10 |
| **do not use** | more | more | more |

The worst signal in the worst language decides. A signal that was not measured is named in the report and never counts as good.
The limits are for the point values; the report shows the 95% interval next to them, because the small test sets can move a file over a limit.

A *quick* check uses a small part of the items and says so in its verdict. It can find a broken file, it cannot prove a good one.
For a language without test sets, only the distance can be measured, on a text that the user gives.

## Test of the rule on Qwen3.5-2B

All 25 files get a verdict from the raw answers that are already in `results/raw/`. Reported, whatever it shows:
- the verdict of each file, also where it is bad for our own published files;
- how often the first two signals alone, which need no answer key, give the same level as the points lost.

The limits are not changed after this. If they turn out badly, that is written down, and a new rule gets a new name.
