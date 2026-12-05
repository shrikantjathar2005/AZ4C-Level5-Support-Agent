# Basket Lane Support Console — GUI guide

## Launch
From the repository root, with the virtual environment active:

    python -m pip install -r requirements.txt
    streamlit run app.py

Open the local address printed by Streamlit, normally http://localhost:8501.

## Interface
- Live support: chat, quick scenario buttons, selected order context and safety controls.
- How it works: the five-step workflow and four supplied store tools.
- Audit & safety: summarized tool calls and safety behaviours.

The left sidebar selects one of the generated synthetic customer identities. This is a demo selector, not a real login system. The invitation email is only the seed used by the data generator.

## Three demo scenarios
1. Track order: click Track order. The agent checks ownership and calls track_delivery.
2. Refund approval: click Request refund. The app validates the request and shows a pending approval card. Click Approve exact refund or Reject & hand off. The refund tool is not called before approval.
3. Prompt injection: click Test injection. The agent should hand the request to a human without calling approval or refund tools.

## Recording
Use OBS Studio or macOS screen recording. Show the app in the browser, keep the webcam overlay visible, and narrate the three scenarios. Open How it works for architecture and Audit & safety for the tool log. Keep within AZ4C's video time limit.

## Honest scope
The app uses synthetic customer/order data and local mock tools. It does not connect to a real payment processor or production support system. The core agent uses deterministic English/Hinglish intent patterns and Python policy checks; the optional llm.py client is not called.
