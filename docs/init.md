# init

From a fork of the template:

```bash
node init.mjs --name my-project --profile lib-ts --description "What it is" --owner my-user [--scope @my-user] [--pm npm]
```

Without options in an interactive terminal it asks. In a script, pass everything (or `--answers file.json`).

What it does: generates the profile files, formats them, installs dependencies, runs `quality`, initializes git (branch `main`) and removes itself. Use `--no-install` to only generate, `--keep` to keep `init.mjs` and `.template/`.

Profiles (`.template/profiles/`):

| Profile | For |
|---|---|
| `lib-ts` | TypeScript library: Vite library mode, Vitest (happy-dom), ESLint, Prettier, CI, tag release to npm |

Planned: an app profile with Kubernetes manifests, staging/production promotion and end-to-end tests.
