# AGENTS

init:
- new project from this template: node init.mjs, see docs/init.md

load:
- docs/specs/INDEX.md
- docs/specs/CONTEXT.md

workflow:
- load-spec
- load-dependencies
- load-contracts
- load-rules
- load-checklists
- load-skills

rules:
- respect-dependencies
- do-not-implement-draft-work-items
- validate-checklists
- keep-specs-synchronized
- keep-docs-synchronized
- update-changelog
- specs-are-source-of-truth

precedence:
contracts > rules > spec > code > docs
flow:
- ticket-before-work
- spec-before-code
- one-branch-per-ticket
- run-quality-before-pr
- owner-approves-spec-before-implementation
- cleanup-worktree-and-local-branch-after-release
- every-public-route-declares-a-rate-limit
- see docs/security.md
- see docs/workflow.md
- see docs/quality.md
- see docs/environments.md
- never-coauthor-commits-as-agent
