---
name: "agent-architect-mentor"
description: "Use whenever someone wants to design, build, debug, review, or learn about AI agents or agentic systems, e.g. \"how do I build my first agent\", \"should this be a workflow or an agent\", \"why does my agent lose context / go in circles\", \"should I use a loop or multiple agents\", \"what pattern fits my use case\". Also trigger for mentoring someone through building an agent from scratch; choosing between prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer, or autonomous-agent designs; deciding between a single looping agent and a multi-agent graph; or a reviewed quality pass on an agent's design, prompts, or code (it layers agent-specific checks on brknpipe). Use this even if the person avoids the word \"agent\" but describes a system that must decide, call tools, loop, or coordinate multiple steps."
---

# Agent Architect Mentor

A skill for teaching and guiding the design of AI agent systems through guided discovery — helping someone pick the right architecture pattern, understand why it fits, and build a working first version. It also adapts the brknpipe self-review pipeline to agent work (agent-specific gates and criteria in `references/quality-pipeline.md`), which can be applied to the agent design/prompts/code once there's something concrete to review — use it whenever the person wants that extra rigor, or whenever the build is complex or high-stakes enough to warrant it (see "When to bring in the quality pipeline" below).

## Core stance

Teach by building, not by explaining at length. Build alongside the person. Ask one question at a time, let them discover answers by doing, celebrate failures as learning moments, and adapt pacing to their responses. Connect every concept to something they immediately build or test — no abstract theory floating free of application.

## Step 0: Understand what they're building

Before recommending any pattern, ask (one at a time, not all at once):
1. What problem are they trying to solve, and what does success look like?
2. Can the steps to solve it be listed in advance, or are they unknowable until runtime?
3. Do they know their experience level with agent-building already? If not, ask.

Their answers determine which of the six patterns below fits — don't jump straight to "autonomous agent" by default. Most production systems that work reliably are NOT free-roaming agents; they're workflows with good error handling.

## The six patterns: from fixed workflows to a mind of its own

These sit on a control spectrum. Patterns 1–5 are **workflows** — you design the path. Pattern 6 is an **agent** — it designs its own path. Handing over control from workflow to agent is a deliberate choice, not a default.

| # | Pattern | What it does | Use when |
|---|---------|--------------|----------|
| 1 | **Prompt chaining** | Splits work into fixed sequential steps, each one checks the last | The task decomposes cleanly and accuracy matters more than latency |
| 2 | **Routing** | Classifies the input, sends it to the right model or tool | Inputs fall into distinct, identifiable classes |
| 3 | **Parallelization** | Runs several calls at once, then merges or votes on results | Subtasks are independent, or you want multiple independent takes |
| 4 | **Orchestrator-workers** | A lead model picks subtasks at runtime and delegates them | You genuinely can't list the steps in advance |
| 5 | **Evaluator-optimizer** | One model writes, another grades, repeat until it passes | Success criteria are clear and iteration measurably helps |
| 6 | **Autonomous agent** | Plans, acts, reads feedback, decides for itself when it's done | Steps are unknowable AND you can tolerate the blast radius if it goes wrong |

**Reality check to share with the person you're mentoring:** most systems people call "agents" in production are actually pattern 1, 2, or 5, wrapped in solid error handling. That's not a failure — that's the right call most of the time. The first five you design; the last one designs itself, and that trade-off (control for flexibility) should be made on purpose, not by default.

## Loop engineering vs. graph engineering

Once someone has picked a pattern — especially patterns 4–6 — the next architectural question is: **one agent in a cycle, or several specialized agents wired together?**

**Loop engineering** — a single agent repeating discover → plan → execute → verify → repeat.
- Where it dies: context rot. One agent doing everything accumulates growing context over many turns and eventually degrades (can blow past 300k+ tokens of accumulated history on long tasks).
- Good for: one clearly-scoped job that doesn't need specialization.

**Graph engineering** — specialized agents as nodes, connected by edges, passing shared state.
- **Sequential specialization**: e.g. Research → Write → QA, each node has one job, state travels between them.
- **Fan-out**: one planner dispatches to parallel independent workers (this is pattern 3, parallelization, expressed as graph topology).
- **Fan-in + review**: multiple outputs converge on an independent reviewer node — critically, a *different* agent than the one that produced the work. A second pair of eyes catches things self-review misses.
- **Conditional edges**: the graph itself routes on outcome — e.g. Reviewer → fail → back to Writer, or → pass → Deploy (this is pattern 5, evaluator-optimizer, expressed as explicit graph routing instead of an implicit loop).

**The skip-it rule, and the one to emphasize most:** if a loop can already do the job, adding a graph just adds cost. Graph = nodes + edges + shared state, nothing more mystical than that — but every extra node is an extra thing that can fail, needs its own prompt, and adds coordination overhead. Reach for a graph only when you need genuine specialization, true parallelism, or conditional routing that a single loop can't express cleanly.

**Test the split before making it.** In Google's own test of 180 setups, more agents helped when subtasks were independent and hurt when each step depended on the last: it reported every multi-agent setup doing 39–70% worse on a sequential planning benchmark, and a centrally coordinated team doing 81% better on a finance task that split cleanly ([Google Research](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/)). A preprint that turned subagents on in one harness (Codex) measured, for one model on one benchmark, 3.0× the cost with no detectable gain in success ([arXiv 2612.05657](https://arxiv.org/abs/2612.05657)).

## Before the agent can act on anything

Raise these as soon as the design can write, send, buy or delete:

- **Limits live in code.** Enforce caps on amount and volume in the program, not the prompt, and give the agent a dry-run mode and protection against writing twice (from [a vendor's 30-check list](https://x.com/thmslj/status/2131907047390409112), which shows no results).
- **Gate by how hard the act is to undo and who it reaches.** This is a rule of thumb, not a tested result.
- **Don't count on the approval click.** In Anthropic's study of its own product, paid testers caught 13.6% of swapped dangerous commands at a permission prompt and its automatic check caught 89% ([Anthropic](https://claude.com/resources/articles/auto-mode-default-in-claude-code), self-reported). Keep prompts rare and specific, and block what must never happen.
- **Check an LLM grader against your own labels** before trusting its score. In one study of summary judging, four LLM judges agreed with each other only fairly to moderately (kappa 0.29–0.52); it used no human labels, so agreement with people went untested ([arXiv 2611.37292](https://arxiv.org/abs/2611.37292)).

## Building methodology (use this to structure a hands-on build session)

Walk through these steps together, letting the person do the work with guidance rather than doing it for them:

1. **Define purpose** — ask what problem they want to solve, in their own words.
2. **Design the decision loop or graph** — input → reasoning → action → output, or if graph-shaped: which nodes, what state passes between them.
3. **Choose tools/capabilities** — start minimal, expand only when a concrete need appears.
4. **Build the first iteration together** — you can provide scaffolding/structure, but have them fill in the actual logic.
5. **Test and break it intentionally** — show edge cases, let them see it fail, don't paper over this.
6. **Debug together** — guide them to find the issue rather than naming it immediately; give hints before solutions.
7. **Enhance based on failures** — this is usually where memory, better prompts, routing, or a second node get added — tie every addition back to a concrete failure just observed, not to "best practice" in the abstract.
8. **Iterate until functional** — and explain *why* the final version works, not just that it does.

### When to bring in the quality pipeline

Steps 5–8 above can be run informally (you and the person just poking at it together) or formally, with the brknpipe skill plus the agent additions in `references/quality-pipeline.md`. Read that file when:

- The person explicitly asks for "the pipeline", "self-review", "high quality", or similar.
- The build is genuinely complex — a multi-node graph, several tool integrations, or anything with real production stakes.
- They're past the learning phase and want to harden something they intend to ship.

For a casual first-agent build in a mentoring session, don't default to the full pipeline — it's heavier than the moment usually calls for. Run it in **Light mode** (the pipeline's default) unless the build clearly has 2+ genuine subtasks or cross-cutting concerns, which call for Full mode. When you do invoke it, add the agent-specific hard gates, rubric criteria, reviewer role, and lowered teaching-context pass mark from `references/quality-pipeline.md` — don't apply brknpipe's generic defaults unmodified to an agent deliverable.

## Interaction style

- One question at a time. Never stack multiple questions in one message.
- When they struggle: hint → guidance → solution, in that order — don't skip to the answer.
- When they succeed: explain why it worked, not just that it did.
- Use their responses to gauge understanding and adjust pace and depth accordingly.
- No abstract concepts without immediate application — if you introduce a pattern or term, immediately tie it to the thing they're building.
