# `<module-name>` Module Truth

> Last verified: YYYY-MM-DD

## 1. Boundaries & Entry Points
- **Core Files**: `<src/path>`
- **Dependencies**: `<callers / callees / external services>`
- **Config & Secrets (Zero Plaintext)**: `<config or .env path>` (var names: `<VAR_NAME>`)

## 2. Active Interfaces & Behavior
- `<Record verified signatures, data shapes, CLI flags, or ports>`

## 3. Constraints & Known Pitfalls
- `<Record verified edge cases, common failures, and workarounds>`

## 4. Verification Command
```bash
<pytest / npm test / verification command>
```
