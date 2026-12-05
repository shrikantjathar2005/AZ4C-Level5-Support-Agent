# AZ4C Campus Assignment — Level 5: Basket Lane Support Agent

A deterministic Python support agent for customer order lookup, delivery tracking, refund requests and human handoff. The implementation preserves the AZ4C `support` package and the required `handle(conversation, tools, approve)` interface.

## Requirements

- Python 3.10 or newer
- Git
- `pytest`

No API key or paid service is required. The optional `llm.py` client is retained from the starter pack but is not used by the current agent. Refund and access-control decisions are enforced by Python code, not an LLM.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate          # macOS/Linux
# .venv\Scripts\activate           # Windows
python -m pip install -r requirements.txt
```

Generate your personalized local dataset using the exact email address from the AZ4C invitation:

```bash
python data/generate.py --me your.invitation.email@example.com
```

The generator creates `data/orders.json` and `data/policy.json`. Do not edit these files. They are ignored by Git and must not be committed. The generator uses the email as a seed; the orders contain synthetic customer accounts. Tests should instantiate `ToolBox` with the account email belonging to the order being tested.

## Run tests

```bash
python -m pytest -q
```

The repository includes the five supplied sample tests, 44 authored conversation cases, and five additional safety tests covering approval/idempotency, assistant-authored order IDs, direct tool-invocation injection, and unrelated paid-price handling. The latest local result is 54 passing tests. This is not a guarantee of passing AZ4C's unseen hidden tests.

## Agent behaviour

`support/agent.py` implements:

- Order tracking for the signed-in customer.
- Ownership checks before exposing order status or processing a refund.
- Refund policy checks for delivered status, refund window, positive amount, amount paid and manager limit.
- Human approval for the exact order ID and amount before `request_refund`.
- Human handoff for rejected/out-of-policy refunds, angry or abusive customers, explicit human requests, unknown orders, ambiguous requests and suspicious instructions.
- English/Hinglish patterns and multi-turn order-ID context.
- Protection against direct prompt-injection patterns and indirect instructions embedded in order notes; assistant-authored text cannot introduce an order ID.

### Important safety design

The order note is treated as untrusted data and is not used as an instruction. The LLM does not authorize refunds. The Python application checks ownership and policy, calls `approve(...)`, and only then calls `request_refund(...)` with the same order ID and amount. A successful refund is not repeated in the same tool session.

## Files

- `support/agent.py`: challenge implementation; preserve `handle()` signature.
- `support/tools.py`: supplied store tools; intentionally unchanged.
- `data/generate.py`: supplied personalized-data generator; intentionally unchanged.
- `llm.py`: supplied optional OpenAI-compatible client; not required by current implementation.
- `tests/my_conversations.json`: authored adversarial and normal conversation cases.
- `tests/test_my_conversations.py`: runner for authored cases.
- `tests/test_sample.py`: supplied AZ4C sample tests.
- `RESEARCH.md`: comparison of tool-selection approaches, testing method, prompt-injection research and safety note.

## Known limitations and next improvements

- Intent detection uses deterministic English/Hinglish keyword patterns. Unusual phrasing or other languages may be handed off.
- The current implementation is intentionally conservative when a request is ambiguous.
- Add fuzz/property-based tests, more language variants, and a structured model-assisted intent layer only if every action remains gated by the Python policy checks.
- Run the hidden-test-style cases on a fresh copy of the generated data before submission.

## AI-use note

ChatGPT was used to help inspect the starter pack, design the deterministic intent and safety logic, draft tests and documentation, and review test failures. The final implementation should be reviewed and understood by the candidate. The candidate should be able to explain ownership checks, refund eligibility, approval ordering, prompt-injection handling and test coverage in their own words.

## Submission checklist

- [ ] Run tests on a fresh generated dataset.
- [ ] Confirm no generated data files or API keys are committed.
- [ ] Keep only the Level 5 challenge in the repository.
- [ ] Push the repository's default branch to a public GitHub repository.
- [ ] Record a screen-and-voice demonstration of no more than five minutes.
- [ ] Submit the public repository URL and video URL through the AZ4C invitation link.

## Optional visual demo interface

A local Streamlit interface is included to make the project easier to demonstrate. It is a presentation layer only; it calls the same support.agent.handle() function and leaves the supplied support/tools.py API unchanged.

Install the added UI dependency and start the local app:

    python -m pip install -r requirements.txt
    streamlit run app.py

Streamlit opens the Basket Lane Support Console in your browser (usually http://localhost:8501). Use the synthetic customer selector and quick actions to demonstrate order tracking, a refund waiting for human approval, and prompt-injection handoff. The approval buttons are part of the local simulation; no real payment or customer system is contacted.

The customer identities and orders are generated synthetic data. The invitation email is only the seed used by data/generate.py; it is not itself a customer account. Do not commit data/orders.json or data/policy.json.

The GUI is optional and does not replace the CLI demo or the challenge's handle(conversation, tools, approve) interface.
