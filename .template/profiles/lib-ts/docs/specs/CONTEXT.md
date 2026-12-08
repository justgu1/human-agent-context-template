# CONTEXT

## ARCHITECTURE

style:
- typescript-library

layers:
- public-api
- core
- styles

## STACK

runtime: node >= 22
framework: none (framework-agnostic)
build: vite (library mode)
test: vitest (happy-dom)
infra: github-actions, npm

## LANGUAGE

code: en
comments: en
specs: en
docs: pt-BR

## NAMING

files: kebab-case
classes: PascalCase
functions: camelCase
variables: camelCase
constants: UPPER_SNAKE_CASE

## GLOBAL_CONSTRAINTS

api:
- semver-strict
- every-public-export-has-a-test

styles:
- css-layers
- design-tokens-as-custom-properties
- no-global-selectors-outside-base-layer

## ADRS

### ADR-001

status:
date:
decision:
reason:
consequences:

## INTEGRATIONS

| service | purpose | owner |
|----------|----------|----------|
| npm | package registry | {{owner}} |

## GLOSSARY

| term | definition |
|----------|----------|
| theme | set of design tokens applied under `data-theme` |
