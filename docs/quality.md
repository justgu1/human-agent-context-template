# Quality standard

The same bar for every project; the tools change per stack.

- **One command:** `quality` runs format check, lint, typecheck, unit tests and build. CI runs exactly that command.
- **Tests observe behavior from the outside.** No tests of implementation details.
- **Strict types** and no unused code.
- **Format on init:** the project starts formatted so the first check passes.
- **Dependencies:** lockfile committed, installed with the frozen lockfile in CI.
- **Apps add:** end-to-end tests, accessibility checks, and a smoke test after each deploy.
- **Libraries add:** type declarations in the package, an `exports` map, and a tag-driven release with provenance.
