---
name: lead-worker
description: "Run work as a lead that assigns staged tasks to workers, or as a worker that received such an assignment. Use only when the user or the project says to operate that way: '감독으로서 워커에게 맡겨', '워커로 이 지시를 수행해', 'supervise these workers', a project document that defines lead/worker signals, or an assignment that names this skill. Defines the brief, stage authority, waiting, and reporting; the transport is whatever the environment offers — built-in subagents, the peer CLI, or a Herdr or hc terminal. Not for ordinary parallel work inside one task (plan-and-build §4) and not for delegating one review (codex-delegate, claude-delegate)."
---

# Lead and Worker

A lead splits work into stages, assigns each to a worker, and decides what happens next. A worker
does the assigned stage and reports. The protocol is the same whichever model plays either role,
and whether the two are different models or the same one.

Use it when that way of working was asked for. A task that merely could be split does not select
it; `plan-and-build` §4 covers splitting inside one task.

## 1. Read the project's convention first

A project that already runs this way has its own rules: where assignments and reports live, how
they are named and numbered, which stages need whose approval, what a worker may run. Read them
and follow them. Everything below is the default for what the project leaves unsaid.

## 2. Pick the transport from the environment

Check in this order and use the first that fits what the task needs. The user's stated choice
overrides the order. A Herdr or hc row applies only when the user or the project has said to
work through that tool and its guide is available; the environment variable alone, or a missing
guide, falls through to the next row.

| Environment | Transport | Read before using |
|---|---|---|
| `HERDR_ENV=1` | Herdr panes and agents | the `herdr` skill |
| `HC_TERMINAL_ID` set, `HERDR_ENV` not `1` | hc background terminals | `hc --skill` |
| Neither | The client's built-in subagents | — |
| No subagent tool, peer CLI installed | `codex exec`, one call per stage; `claude -p` for read-only review stages only | `codex-delegate` / `claude-delegate` |
| None of these | Return the brief for the user to deliver | — |

Built-in subagents are enough for most staged work, and nothing here requires a terminal
multiplexer. They do not give you three things, so choose a terminal or CLI transport when the
task needs one of them:

- a separate worktree or filesystem permission per worker;
- work that continues after the lead's session ends, or signals that survive a restart;
- a worker from the other model family.

Two workers editing the same repository at once need disjoint file ownership or separate
worktrees whatever the transport.

## 3. The brief (lead)

A worker starts without the lead's context. Each assignment states:

- the worker's role and the task identifier, and this skill's name so the worker reads it;
- the repository, worktree, and the files it may edit — and those it must leave alone;
- what to read first (spec, prior report, the lead's instructions);
- **what this stage allows**: investigate only, implement, run which commands, commit or not;
- **the wait point**: where the stage ends and the worker stops for the lead;
- where the result goes — a named file, a signal, or the reply — and what it must contain;
- the verification expected, and existing evidence the worker may reuse.

A lead grants a stage only what the user granted the lead. Committing, pushing, writing outside
the repository, and handing implementation to another model go into a brief only when the user
allowed them.

Send one instruction through one channel. The same assignment as both a signal file and a direct
prompt gets done twice or read as two tasks.

## 4. Stage authority and waiting

Permission is per stage. Finishing a stage, or having been allowed something in an earlier one,
does not carry over.

- **Worker:** do the assigned stage, then stop at its wait point and report. Reaching the wait
  point is the stage's completion — do not start the next stage because it looks obvious. Make
  low-risk reversible choices inside the stage yourself and say what you chose. When a decision
  changes scope, a contract, or files outside your ownership, stop and ask, stating the decision
  needed and the evidence so far.
- **Lead:** answer questions, approve or redirect, and assign only the next stage. A stop or a
  correction from the lead or the user replaces the earlier instruction for everything after it.

A signal file existing, or a worker process exiting, proves neither success nor permission.
Read the report.

## 5. The report (worker)

Completion, a question, and a blocked or stopped state are different reports; say which this is.
A completion report gives:

- what changed, and the branch and commit when there is one;
- the checks run, their results, and what was not verified;
- anything left dirty or generated, and why;
- assumptions made and decisions the lead still owes.

On resume, find the last instruction you finished and the newest one addressed to you before
doing anything.

## 6. Accepting work (lead)

Read the worker's report and its diff before integrating: ownership respected, evidence matches
the claim, nothing outside scope. Reuse the worker's passing checks and run only what the
combination newly connects. When workers' results conflict, the lead decides from the code and
records the decision where the project keeps them.

## Boundaries

- A "checkpoint" here is a stage report to the lead. A Git checkpoint or handoff is
  `safe-checkpoint`, with its own authority for commit and push.
- A worker assigned a read-only review follows `evidence-first-review`; a result path the lead
  named is the one file it writes, and the lead may name one only inside the write scope the
  user gave the lead.
- This skill starts no daemon, hook, or watcher. Watching terminals is the environment's job.
