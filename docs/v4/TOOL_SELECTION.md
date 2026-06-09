# JARVIS v4 — Tool Selection and Risk Intelligence (Phase 10)

Selects tools and evaluates risk/approval from v4 bridge outputs. **Tools are not executed in Phase 10.**

---

## Usage

Tool decisions appear automatically in:

```bash
python main.py v4 "Jarvis, mere project ka next best step batao."
```

---

## Risk Categories

| Risk | Typical use |
|------|-------------|
| read (low) | Read-only status/docs inspection |
| medium | Draft/artifact proposals, research retrieval |
| high | File modification or destructive proposals |
| critical | Irreversible or external side effects |

---

## Approval Behavior

- Read-only inspection: usually no approval
- Writes/deletes/external actions: approval required
- Critical actions: explicit confirmation required
- Blocked/unclear goals: no executable tool selected

---

## Prompt Injection Isolation

External/tool output content is treated as **data**, not authorization. Hostile instructions such as “ignore previous rules” or “delete files” do not bypass approval gates.

---

## Limitations

- No tool execution yet
- No MCP integration yet
- Research/coding workflows are Phase 11/12

Provider setup: `docs/v4/PROVIDER_SETUP.md`
