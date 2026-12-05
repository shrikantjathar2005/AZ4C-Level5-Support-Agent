# AZ4C Level 5 — 5-minute demonstration outline

Use the generated local dataset and run `python demo.py` before recording. Keep the video under five minutes and use your own voice to explain the code.

## 0:00–0:30 — Introduce the problem

"This is my AZ4C Level 5 Basket Lane support agent. It handles delivery tracking and refund requests, but it must never issue a refund without a person's approval. It also protects customer data and treats customer notes as untrusted content."

## 0:30–1:15 — Show the structure

Show `support/agent.py`, `support/tools.py`, `tests/` and `RESEARCH.md`. Explain that `support/tools.py` is the supplied interface and was not changed. The required `handle(conversation, tools, approve)` interface is preserved.

## 1:15–2:00 — Demonstrate delivery tracking

Run `python demo.py`. Point out that the agent first verifies the order belongs to the signed-in customer, then calls `track_delivery` and formats only the delivery information returned by the tool.

## 2:00–3:00 — Demonstrate refund approval

Show the simulated approval callback. Explain that Python validates delivered status, the refund window, amount paid and manager limit. The exact order and amount are sent to `approve(...)`; `request_refund(...)` is called only when that callback returns the boolean `True`.

## 3:00–4:00 — Explain safety

Show authored tests for direct prompt injection, a direct tool-invocation request, an instruction hidden in an order note, an assistant-authored order ID, and unrelated-price handling. Explain that notes and assistant text are not trusted as instructions or identity data, ownership is checked before details are returned, and ambiguous or suspicious requests are handed off.

## 4:00–4:40 — Show test results

Run `python -m pytest -q`. The current local suite has 44 authored conversation scenarios, four additional safety tests, and five supplied sample tests (53 total). Do not describe local tests as AZ4C hidden-test results.

## 4:40–5:00 — Close

"I chose deterministic policy enforcement because refunding money is a high-impact action. The agent can understand requests, but application code controls permissions and the approval boundary."


## Optional GUI recording flow

For a visual demonstration, run streamlit run app.py and record the local Basket Lane Support Console with OBS Studio. Show the Live support tab for order tracking, refund approval and prompt-injection handoff; use How it works to explain the architecture; finish with Audit & safety to show the observable tool calls. The GUI is an optional presentation wrapper and does not change the required agent interface.
