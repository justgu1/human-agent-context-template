# Workflow

One path for every change, for humans and agents.

1. **Spec first.** Behavior lives in `.specs/`. Change the spec before the code.
2. **Ticket first.** Every piece of work has an issue before it starts, in the project board. Status: `Todo` when created, `In Progress` when started, `In Review` when the PR opens, `Done` when closed.
3. **Isolated branch.** One worktree/branch per ticket. Trivial changes can share one PR; bigger work is an epic with one commit per sub-issue.
4. **Test locally.** `npm run quality` must pass (format, lint, types, tests, build). Ask the owner to approve what they can see before opening the PR; if it changes after approval, ask again.
5. **PR.** Reference the ticket (`Closes #n`). CI must be green.
6. **Staging, then production.** For deployed apps, merge to the staging branch is automatic after CI and local approval; only the merge to production is the owner's. See [environments](environments.md).
7. **Document.** Update specs, docs and `CHANGELOG.md` in the same PR.

Agents: never add yourself as co-author in commits or PR text. Keep secrets out of the repo, tickets and logs.
