# CHANGELOG

> Product evolution timeline.
> Updated after every relevant change.

## Format

```text
## [version] - YYYY-MM-DD

### Added
- new feature

### Changed
- behavior change

### Fixed
- bug fix

### Removed
- removed feature

### Security
- security improvement
```
## Unreleased

- Added `init.mjs` and the `lib-ts` profile: fork, run init, get a project that passes `quality` locally.
- Added `docs/workflow.md`, `docs/quality.md`, `docs/environments.md` and `docs/init.md`.

## [Unreleased]

### Added
- Painéis, SLO, sondas e alertas como código (`.template/addons/observability-platform`)
- Base de OpenTelemetry para app Node (`.template/addons/otel-node`) e guia `docs/observability.md`

### Changed
- Specs passam de `.specs/` para `docs/specs/`, no template e no perfil
