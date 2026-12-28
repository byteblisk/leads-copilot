# practice.md: how a ticket is worked

These are the rules for every change in this repo, by me or by Claude Code working for me. Claude Code follows them literally, so they are numbered, concrete and short.

## On every ticket

1. **Read the issue.** Restate it in one line. Stop and ask if it is not covered by `spec.md`.
2. **Plan.** Write 3 to 5 lines and name the files you will touch. Wait for approval.
3. **Branch.** `git checkout -b <issue number>-<short-name>`, for example `git checkout -b 4-phone-dedup`.
4. **Build** the smallest change that meets the issue's "Done when" list. Nothing outside it.
5. **Test.** Run `pytest`. Add a test for every "Done when" line of the ticket. If the change touched `prompts/`, `copilot/tools.py`, `copilot/agent.py` or the model settings, also run `python evals/run_evals.py` and compare with the last line of `evals/history.csv`.
6. **Docs.** If a decision changed, update `architecture.md` (the table under "Decisions") in the same branch.
7. **Commit** with the issue number: `Normalize phones and skip duplicates (#4)`. One ticket, one commit, unless the PR asks for fixes.
8. **Pull request** with the three numbers pasted in: tests passed, eval pass rate against the baseline (or "not needed: no prompt, tool or model change"), and tokens per eval run. Link the issue with `Closes #<n>`. A bug found on the way becomes a new issue with the `bug` label and a link back. Do not fix it in this branch.

## Never

- Edit `.env`, or put a key, a password or a database URL in any file.
- Write to Airtable from the chat agent. The agent's tools are read-only (see `architecture.md`).
- Push to `main`. Every change reaches `main` through a pull request with a green CI run.
- Skip step 5, or change a test so that it passes.
- Call the real model in `tests/`. Tests use the fake model in `tests/fakes.py`. Only `evals/` calls the real model.

## When the gate is red

- **Tests fail:** fix the code in the same branch. Never skip the test.
- **Eval score drops** below the baseline: open the failed cases (which tool, which wording). It is usually one sentence in the prompt. If unsure, revert the prompt and keep the code.
- **Tokens per eval run jump:** check the model, the effort and the history cap. Cost is a regression too.
