# ODYS AI engineering efficiency policy (Abram, 29 Nov 2026; m373)

**Goal:** the most useful, verified engineering work for the least model usage. **Quality is never the saving.** This is Abram's policy, kept short; CLAUDE.md points here.

## 1. Model routing

- **Sonnet by default** for implementation, tests, ordinary debugging and research workers.
- **Haiku** for mechanical work, simple investigations and log analysis.
- **Opus** for difficult architecture, complex debugging and important independent reasoning (benchmark and method reviews).
- **Independent product review:** ChatGPT or another model, outside this repo.

In practice, Claude Code sets the model for each worker it starts. The lead session's own model is the one Abram picks (`/model`), and Claude can't switch it.

## 2. Context

- Search before reading; read only the relevant files, and only the part needed.
- Don't re-read unchanged files.
- Use existing documents rather than regenerating them.
- Keep CLAUDE.md to permanent rules.
- Start an unrelated task with `/clear`; continue a long one with `/compact` (Abram's commands).

## 3. Parallel work

- **One owner per feature.** The lead engineer integrates and decides.
- **Workers only for genuinely independent work:**
  - research;
  - read-only audits;
  - independent reviews;
  - a targeted investigation.

  Never for small sequential steps.
- **Never two workers on the same files.** A worker that changes code gets its own worktree.
- **Each worker returns concise findings:** the evidence, the affected files and the recommended actions.
- **No more workers than there are useful independent tasks.**

## 4. Testing, staged

1. Targeted tests after a change.
2. The subsystem's tests after integration.
3. The full suite, the London gate and the app builds at a release or batch checkpoint.
4. Repeated runs only where nondeterminism or performance is being measured.

**Documentation-only changes don't rebuild the apps. A required final check is never skipped,** and no test is claimed as passing unless it ran on the stated commit.

## 5. Output

- **No narration of small steps.** Report at milestones, with results, decisions and blockers.
- Generate reports from test outputs. Keep full logs in files, not in the conversation.
- Never repeat an earlier report. Update the decision log; don't rewrite its history.
- Always state outstanding risks and failed checks.

## 6. Discipline

- Separate research, implementation and review.
- Keep the quality gates, the frozen build and the release boundaries.
- The matching engine stays in shadow mode until Abram approves otherwise.
- Record the commit and data version behind every result.

## 7. Each batch ends with

1. What was achieved.
2. What was verified, on which commit.
3. What failed.
4. Usage or process waste found.
5. Remaining risks.
6. The best next task.

**Progress is measured** by verified improvements, defects fixed, quality gates, latency and real-user experience. It is never measured by agents, tokens, files, commits or pages written.
