# Environments (deployed apps)

Applies to the app profile (libraries have no environments).

- **One image for every environment.** Environment-specific values (environment name, public URL, third-party ids) are read at startup, never baked at build time. An endpoint (`/version`) returns the commit the image was built from.
- **Manifests:** a `base` with what is equal and one overlay per environment with only what changes. The production overlay renders the same as before any reorganization.
- **Staging** follows the `homolog` branch: merge publishes the image, staging runs it, end-to-end tests run against it.
- **Production runs the image pinned by digest in the repository.** Promotion is a merge of `homolog` into `main` (merge commit): a workflow takes the tested commit, requires green CI and end-to-end tests on it, writes its digest in the production overlay, checks `/version` and smoke tests, and reverts itself if they fail.
- **Staging is closed:** access protection in front, a test database, and a captured mailbox instead of real mail.
- **Every system runs resilient to multiple copies** (normally one), with migrations under a lock.
- **Telemetry:** every environment sets `service.name`, `service.namespace` and `deployment.environment.name`, so environments are separate from day one.
