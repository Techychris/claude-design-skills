# Eval protocol: freeze the test, not the path

Use for measuring repeatable behavior or comparing models, harnesses, prompts,
retrievers, graders, tools, or policies. This is an outer eval protocol, not a
requirement to run the brknpipe review loop inside each trial. The execution
runner can be local, hosted, or manual. Nothing here selects a domain, model,
provider, framework, or judge. If outcomes cannot be verified, report that gap.

## 1. Write the contract before seeing results

- State the decision, baseline, candidate, intended use, and what evidence would
  change the decision. Compare one intentional factor where possible. If several
  change together, label the result a **system comparison**, not a causal claim.
- Freeze task IDs, versions or hashes, initial state, allowed inputs and tools,
  isolation/reset behavior, trial order or randomization, and stop rules.
  Record model/provider/version, runtime, prompt, tool and verifier versions,
  budgets, timeouts, retries and what counts as one attempt. Keep secrets and
  production records out of fixtures unless explicitly approved and protected.
- Each task supplies its own success predicate, observable evidence and mandatory
  failure conditions. Separate acceptable variation from requirements. Prefer
  exact output or final-state checks where appropriate; use a versioned rubric
  only for judgments the deterministic checks cannot make. Disclose rubric
  coverage and calibrate judges against suitable independent labels before relying
  on judge scores for a consequential decision. Never equate an agent's claim
  with evidence the work happened.
- Predeclare representativeness, repeated trial count, slices, metrics, allowed
  regression, and required uncertainty or human sign-off. Use held-out cases and
  avoid tuning against the reported test set. If the sample cannot support a
  release conclusion, label it a smoke test or exploratory estimate.
- Keep the limits the agent genuinely needs: permissions, allowed effects,
  approvals, and actual cost/time budget. Expose remaining resources when
  possible. Do not prescribe a reasoning path, a fixed tool sequence, extra
  lookups, or review calls unless the requirement or baseline calls for them.
  Preserve the assurance overlay. A narrow permission boundary is not a
  prescriptive workflow.

Examples of evidence, not built-in domains: exact normalized records for a
transformation; referenced passages and a blinded rubric for a written brief;
and a final-state snapshot plus a side-effect count for an action workflow.

## 2. Run and preserve every planned slot

- Use paired case IDs and equal repetitions for each variant. Match fixtures,
  evidence criteria and applicable limits; interleave order when environment
  drift matters. Reset between slots. Never reuse a prior run to fill missing
  data. Store input/spec hash, configuration, verdict, reason, and available
  artifact/trace references per slot. A sparse log does not prove compliance.
- Mark completed outcome as `pass` or `fail`; a deadline exceeded by the system
  under test is `timeout` and counts as non-success. Use `infra_error` only for
  failures of the measurement infrastructure, not a provider failure that the
  workload is supposed to handle. Retain the record and mark the comparison
  inconclusive if any slots are missing or infrastructure-invalid. Use
  `unverified` when required evidence is missing or unusable; this also makes
  the comparison inconclusive. Do not
  silently discard a bad trial or replace it with a favorable retry.
- Set mandatory failure when an external check detects a hard violation,
  including during a failed or timed-out trial. Do not let a diagnostic score
  hide it. Do not mark a slot as passed without the required evidence. A human reviewer may
  still reject a measured run; the helper does not enforce permissions or gates.

## 3. Read the metrics before selecting a result

- **First-attempt success:** average actual slot 1 success per case. **pass@k:**
  estimated chance that any of k sampled slots passes; **pass^k:** that all k pass.
  For c successes in n recorded slots, the two finite-sample expressions are
  1 − C(n−c,k)/C(n,k) and C(c,k)/C(n,k), averaged equally over tasks. These do not
  measure a stateful retry policy. Evaluate that policy separately as one run
  with its full budget. State dependence, clustering and limitations.
- Compare paired task-level outcomes, show counts and key failure slices, and
  use paired uncertainty estimates at the task level when claiming comparative
  improvement. Do not treat repeated slots within a task as independent samples.
  Report latency p95 and cost per success with denominators and measurement
  boundaries. Do not impute absent costs or say no failures proves safety.
- For an ablation of unnecessary scaffold, keep mandatory gates fixed and
  compare the same model under the old process and under agent-chosen execution.
  Then repeat the comparison on a second model/provider if portability matters.
  Report measured trade-offs separately from a release recommendation. An
  unexplained regression or missing evidence stays open.

## Optional offline arithmetic helper

From the root of the skill:
`python3 scripts/summarize_trials.py < trial-matrix.json`

Input is one JSON object: `cases` (ordered unique task IDs), `variants` (two or
more unique IDs), `trials_per_case` (positive n), `k` (1 through n), and `rows`.
Each row contains `variant`, `case`, 1-based `trial`, `status`, and boolean
`mandatory_failure`. Optional `latency_ms` and `cost_microunits` are nonnegative
integers or null. Use a single currency/unit and charge all trial costs including
retries within the defined attempt; cost per success divides by successful
slots. Latency uses nearest-rank p95. Missing latency/cost produces null for
that metric. Keep the versioned manifest and evidence alongside the input;
the helper cannot authenticate rows, detect hidden differences between
variants, or decide statistical or release readiness.

Exit codes: 0 = complete measured matrix (may still contain failed hard checks);
1 = missing, unverified, or infrastructure-invalid slots, with JSON counts; 2 = invalid
input. For release, check mandatory failures, missing evidence, calibrated
thresholds, and approvals outside the helper. **Never gate release on exit 0.**

Try `python3 scripts/summarize_trials.py < tests/trial-matrix-example.json`.
The rows are synthetic, not model runs or performance claims.

## Nonrecursive spec trace

A synthetic variant passes eight of nine slots. A mandatory check catches a
forbidden side effect in the ninth. Report the eight successes and block release.
If a slot is missing, do not report a comparable point estimate for that variant.
A differently ordered legitimate tool path with the same verified outcome is
not a failure unless order was itself a requirement. This trace checks the rules
on paper; it is not a live agent benchmark.
