# Zambo Receipts for Agentic Commerce

**Free 72-hour trial, live now:** claim your trial key at https://zambo.dev/pricing/#free-trial and run one real job right away (the 72-hour clock starts at your first work call). No card needed. After the trial, a $0.99 Day Pass finishes the day, and $29 covers the month.

Every AI agent purchase gets a verifiable receipt.

When an AI agent buys something on your behalf, the payment record alone does
not prove what the agent actually did: which job it was working on, what it
decided to buy, or whether the thing delivered matches the thing ordered.
Zambo closes that gap. The purchase runs inside a Zambo job, every step is
logged, and at the end the job wraps into an **AER-1 receipt** whose record
binds the PayPal capture id, the amount, and the item. Anyone with the
receipt link can check the saved record later and confirm it has not changed.

Built for the PayPal AI Hackathon (Devpost).

## How it works

1. The agent works through Zambo at https://zambo.dev/mcp. One session id binds its calls into a job.
2. It creates a PayPal Sandbox order (Orders API) and journals the order id into the job with `journal_log` (Zambo's log for actions performed outside Zambo), which issues its own receipt.
3. It captures the order; the capture id, amount, and item are journaled into the same job the same way.
4. The agent wraps the job with the `handover` tool. Zambo issues an AER-1 receipt at
   `https://zambo.dev/run/{receipt_id}` binding the PayPal capture to the
   full job record.
5. The buyer opens the receipt link and cross-checks the capture id against
   PayPal. The receipt proves the saved record was not changed; the claim
   itself can be checked against the original payment record.

## Run it

Requirements: Python 3.10+, a PayPal Sandbox app (free at
developer.paypal.com, Apps & Credentials, Sandbox toggle).

```bash
pip install requests
export PAYPAL_CLIENT_ID=your-sandbox-client-id
export PAYPAL_CLIENT_SECRET=your-sandbox-secret
python3 demo.py
```

Sandbox only: the demo uses PayPal's sandbox API and a published sandbox
test card. No real money moves. Zambo's 72-hour free trial covers the demo's calls; picking up and verifying receipts is always free.

## Stack

- PayPal Orders API (Sandbox) for the agent checkout
- Zambo MCP (https://zambo.dev/mcp) for the job record and wrap
- AER-1 (draft-zambo-aer1-26, IETF Internet-Draft) as the receipt format

## License

MIT. Copyright (c) 2026 Brennan Zambo.
