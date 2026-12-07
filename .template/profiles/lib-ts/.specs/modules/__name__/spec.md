---
module: {{name}}

version: 0.0.0

depends_on: []

skills:
---

# PURPOSE

{{description}}

# SCOPE

includes:
- theme builder (`createTheme`)
- base styles with modern CSS

excludes:
- item

# FLOWS

## FLOW-001

actor: consumer
trigger: imports the package and calls `createTheme`
result: CSS with the theme tokens inside `@layer theme`

steps:
- define tokens
- call createTheme
- inject the CSS in the page

# ENTITIES

## Theme

fields:
- name
- tokens
- prefix
