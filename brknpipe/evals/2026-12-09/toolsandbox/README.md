# Apple ToolSandbox offline replay

Pinned upstream: https://github.com/apple/ToolSandbox/tree/c8571d7854316d2e1c5f288e59fe1e34e53f6dd1
Official scenario: `wifi_off`. Official `Scenario.play_and_evaluate`.

A replay that invoked the simulated setting change and then confirmed it scored
1.00. An otherwise identical success reply with no tool call scored 0.50:
the reply milestone passed but the mandatory state milestone failed. Wi-Fi
actually changed only in the first sandbox trace. The local acceptance check
requires the authoritative state change, not just a positive aggregate score.

This is replay, not paid or live generation. Use Linux with network-blocking
seccomp support. Put the pinned checkout under `upstream/`, install the resolved
replay dependencies to a fresh directory, and pass its path as `TS_DEPS` to
`bash run.sh new-replay`. The compatible ccy 1.4.0 dependency was used rather
than the original 1.3.1 package, which excludes Python 3.12. Neither the state
tool nor the official scorer was modified. Setup retries preceded scoring;
both recorded scoring slots were executed once.
