# JARVIS v3.5 Development Rules

## Architecture Rules

- No guess-based repairs
- Inspect actual execution flow before patching
- No regex expansion
- No phrase-based intent mappings
- No hardcoded user-facing responses in lower modules
- cognitive_selector is final response authority
- Orchestrator coordinates only
- Memory, knowledge, semantic examples must remain separate
- One change at a time
- Compile after every modification

## Workflow

Before editing:
1. Identify affected files
2. Explain root cause
3. Show planned change

After editing:
1. Run py_compile
2. Show diff summary
3. Show runtime verification

## Current Goal

Build a GPT-style learning assistant:
input
→ learned examples
→ semantic similarity
→ teacher fallback
→ verified learning
→ future local inference

Do not create random test files.
Do not create architecture modules without approval.