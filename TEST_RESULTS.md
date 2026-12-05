# Local test results

Last run: 5 December 2026

Command:

```bash
python -m pytest -q
```

Result:

```text
53 passed
```

Breakdown:

- 5 supplied AZ4C sample tests.
- 44 authored conversation scenarios in `tests/my_conversations.json`.
- 5 additional safety tests: duplicate-refund prevention, strict boolean approval, assistant-authored order-ID rejection, direct `request_refund` tool-invocation injection, and paid-price versus requested-refund amount handling.

The sample tests were run against the personalized dataset generated with the AZ4C invitation email. The authored tests use a fixed synthetic fixture. These are local results only; they do not establish that AZ4C's hidden tests will pass.
