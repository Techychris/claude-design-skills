# Paired public benchmark smoke

The same named model (`gpt-6.2-sol`, medium reasoning effort) answered an unchanged
set of eight prompts from each public suite. One fresh agent per suite/condition
answered all eight cases. Control used ordinary guidance; treatment applied
brknpipe Light with review evidence kept outside the graded answer. The supplied
GSM8K final-answer transport was common across conditions. The complete subset
was scored once, after outputs were frozen. Case IDs and original output hashes
are in [results.json](results.json); responses and raw transcripts are not
published.

- [Google IFEval source](https://github.com/google-research/google-research/tree/master/instruction_following_eval):
  use the original strict and loose verifiers on the listed original prompt IDs.
  The verifier blob is pinned in the results file. For the footer negative
  control only, append one separate brknpipe audit line before strict re-scoring.
- [OpenAI GSM8K source](https://github.com/openai/grade-school-math): the numeric
  grader uses upstream `extract_answer` and `is_correct` from `dataset.py`
  (same regex and comma handling). Case identifiers are the 1-based source
  test-file rows, not an upstream ID. Pin the grader blob from the results file.

This is an exploratory sample, not a full leaderboard run, and cannot establish
equivalence or general performance. The original official scores and the
one-case IFEval comparator sensitivity check are recorded separately.
