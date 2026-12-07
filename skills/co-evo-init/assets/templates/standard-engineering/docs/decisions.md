# Architecture Decision Records (`decisions.md`)

> Log significant technical choices, rejected alternatives, and trade-offs to prevent repeated debates.

## ADR-001: Adopt Host-Neutral `.co-evo/` Project Memory
- **Context**: Keep project state compact, lazy-loaded, and portable across different AI assistants.
- **Decision**: Store canonical live state in `.co-evo/state.md` (`<= 40` lines) + `.co-evo/modules/*.md`, project thin pointers into host rule files, and keep shared specs/ADRs in `docs/`.
- **Consequences**: Refresh only touched module docs and `.co-evo/state.md` after substantial changes.
