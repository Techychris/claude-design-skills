# Sierra Hyper-τ-Bench offline smoke

[Official Hyper-τ-Bench 1.0.2 source](https://github.com/sierra-research/hyper-tau-bench/tree/210a903136685e047b52564fa6ec6bb188cfffed), exact commit `210a903136685e047b52564fa6ec6bb188cfffed`. Domain: `retail_plus`.

- Official CLI discovery exited 0 and listed six distinct retail_plus construction task IDs. A synthetic unknown task exited 1 with the expected not-found error.
- Seven upstream task-loader tests passed, exercising known task loading, filtering, unknown domain/task handling, and legacy task hiding.
- The official `HyperTauTask` schema accepted all six retail_plus task manifests and rejected a copied manifest with its required `id` removed. No candidate was trained or evaluated; manifests are construction task descriptors, not held-out service outcomes.
- This environment had no Docker/Podman command or socket and no configured benchmark key from the tested providers. The official outer construction loop and the inner customer simulator/judges were not run. There is no success rate, performance comparison, or leaderboard result.

Initial dependency installation failed with ENOSPC; removing unused replicated SOP media allowed the same locked install to succeed. The first CLI/test invocation failed at import because the inherited SOCKS proxy requires an optional module. Unsetting proxy variables for the offline smoke fixed that without changing benchmark code. The observed checks and original evidence hash are in `summary.json`; verbose raw logs are not checked in. The clone was kept pinned, but unused SOP media and disposable install/cache were removed.

brknpipe Light | smoke evidence v1 complete; model benchmark not run | gates 4/4 | break-it n/a | reviewed v1 | same-session review 5/5 (100/80) | outcome pass for smoke only | independent reviewer n/a | untested outer construction, sealed inner evaluation and agent performance.
