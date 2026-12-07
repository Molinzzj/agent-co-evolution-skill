# `<service-name>` Operations Dossier

> Last verified: YYYY-MM-DD

## 1. Deployment & Config Boundaries
- **Compose / Config Dir**: `<remote directory>`
- **Secrets Location (Zero Plaintext)**: `<remote .env path>` (var names: `<VAR_NAME>`)
- **Ports & Networking**: `<logical topology & ports only; never store real personal domains or private IPs>`

## 2. Common Health & Log Commands
```bash
ssh <host-alias> "docker ps --filter name=<service> && docker logs --tail 30 <service>"
```

## 3. Known Pitfalls & Rollback
- `<Record verified gotchas and restore commands>`
