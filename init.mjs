#!/usr/bin/env node
// Transforma o fork do template em um projeto pronto para testar local.
//
//   node init.mjs --name meu-projeto --profile lib-ts --description "..." --owner meu-usuario
//
// Opções: --scope @org (pacote com escopo), --pm npm|yarn|pnpm (padrão npm),
//         --no-install (só gera os arquivos), --keep (não apaga o init),
//         --answers arquivo.json (as mesmas chaves das opções).
// Sem opções e em terminal interativo, pergunta o que falta.
import { spawnSync } from "node:child_process";
import {
  cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync,
  statSync, writeFileSync,
} from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { createInterface } from "node:readline/promises";

const root = dirname(fileURLToPath(import.meta.url));
const profilesDir = join(root, ".template", "profiles");
const profiles = existsSync(profilesDir) ? readdirSync(profilesDir) : [];

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith("--")) continue;
    const key = a.slice(2);
    const next = argv[i + 1];
    if (next === undefined || next.startsWith("--")) out[key] = true;
    else { out[key] = next; i++; }
  }
  return out;
}

const args = parseArgs(process.argv.slice(2));
const answers = args.answers
  ? { ...JSON.parse(readFileSync(args.answers, "utf8")), ...args }
  : args;

async function ask(key, question, fallback) {
  if (answers[key] !== undefined && answers[key] !== true) return String(answers[key]);
  if (!process.stdin.isTTY) return fallback;
  const rl = createInterface({ input: process.stdin, output: process.stdout });
  const reply = (await rl.question(`${question}${fallback ? ` [${fallback}]` : ""}: `)).trim();
  rl.close();
  return reply || fallback;
}

function fail(message) {
  console.error(`init: ${message}`);
  process.exit(1);
}

function run(cmd, cmdArgs, opts = {}) {
  const r = spawnSync(cmd, cmdArgs, { cwd: root, stdio: "inherit", shell: process.platform === "win32", ...opts });
  if (r.status !== 0) fail(`${cmd} ${cmdArgs.join(" ")} falhou`);
}

if (existsSync(join(root, "package.json")) && !answers.force) {
  fail("o projeto já foi inicializado (package.json existe). Use --force para refazer.");
}
if (profiles.length === 0) fail("não há perfis em .template/profiles");

const name = await ask("name", "Nome do projeto (minúsculas, números e hífen)");
if (!name || !/^[a-z][a-z0-9-]*$/.test(name)) fail("--name inválido: use minúsculas, números e hífen, começando por letra");
const profile = await ask("profile", `Perfil (${profiles.join(", ")})`, profiles.length === 1 ? profiles[0] : undefined);
if (!profile || !profiles.includes(profile)) fail(`--profile inválido. Opções: ${profiles.join(", ")}`);
const description = await ask("description", "Descrição curta", "");
const owner = await ask("owner", "Dono no GitHub", "");
const scope = await ask("scope", "Escopo npm (ex.: @dono, vazio para nenhum)", "");
const pm = await ask("pm", "Gerenciador de pacotes (npm, yarn, pnpm)", "npm");
if (!["npm", "yarn", "pnpm"].includes(pm)) fail("--pm inválido");
if (scope && !/^@[a-z0-9-]+$/.test(scope)) fail("--scope inválido (ex.: @dono)");

const vars = {
  name,
  package: scope ? `${scope}/${name}` : name,
  description: description.replace(/"/g, "'"),
  owner,
  repo: owner ? `${owner}/${name}` : name,
  pm,
  ciInstall: pm === "npm" ? "npm ci" : `${pm} install --frozen-lockfile`,
  year: String(new Date().getFullYear()),
};
const fill = (text) => text.replace(/\{\{(\w+)\}\}/g, (m, k) => (k in vars ? vars[k] : m));

function copyProfile(src, dest) {
  for (const entry of readdirSync(src)) {
    const from = join(src, entry);
    let target = entry === "_gitignore" ? ".gitignore" : entry.replace(/\.tmpl$/, "").replace(/__name__/g, vars.name);
    const to = join(dest, target);
    if (statSync(from).isDirectory()) {
      mkdirSync(to, { recursive: true });
      copyProfile(from, to);
    } else {
      writeFileSync(to, fill(readFileSync(from, "utf8")));
    }
  }
}

// a documentação do próprio template não vai para o projeto
for (const path of ["README.md", "docs/README.md", "docs/index.html", "docs/modules"]) {
  rmSync(join(root, path), { recursive: true, force: true });
}
// o módulo de exemplo do template dá lugar ao do projeto
rmSync(join(root, "docs", "specs", "modules", "template"), { recursive: true, force: true });
rmSync(join(root, "docs", "specs", "work-items", "TEMPLATE-001.md"), { force: true });
copyProfile(join(profilesDir, profile), root);
console.log(`init: arquivos do perfil ${profile} gerados para ${vars.package}`);

if (!existsSync(join(root, ".git"))) run("git", ["init", "-q", "-b", "main"]);

// o que sobra do template não faz parte do projeto
if (!answers.keep) {
  rmSync(join(root, ".template"), { recursive: true, force: true });
  rmSync(join(root, "init.mjs"), { force: true });
}

if (!answers["no-install"]) {
  run(pm, ["install"]);
  // o projeto nasce formatado, para a primeira checagem já passar
  run(pm, ["run", "format"]);
  run(pm, ["run", "quality"]);
}

console.log(`
Pronto. Próximos passos:
  1. ${pm} run dev          # desenvolver
  2. ${pm} run quality      # formato, lint, tipos, testes e build
  3. Preencher docs/specs/CONTEXT.md e docs/specs/INDEX.md com o que o projeto é
  4. Abrir o primeiro ticket e seguir docs/workflow.md
`);
