#!/usr/bin/env python3
"""
Zambo Receipts for Agentic Commerce — PayPal AI Hackathon demo.

An AI agent buys a digital good through a PayPal Sandbox checkout. The whole
job runs inside Zambo (the verifiable work layer for AI): the agent's session
binds every call into one job, the PayPal actions are journaled into that job
as external actions, and at the end the job wraps with a handover whose AER-1
receipt binds the PayPal capture id, the amount, and the item, so a buyer can
verify later exactly what their agent bought, from whom, and what was
delivered.

Usage:
  PAYPAL_CLIENT_ID=... PAYPAL_CLIENT_SECRET=... python3 demo.py
  python3 demo.py --simulate-paypal   # rehearsal: PayPal leg simulated and
                                      # labeled as such; the Zambo job and
                                      # its AER-1 receipt are fully real.

Sandbox only. Credentials come from developer.paypal.com (Apps & Credentials,
Sandbox). No real money moves.
"""
import json
import os
import sys
import uuid

import requests

PAYPAL_BASE = "https://api-m.sandbox.paypal.com"
ZAMBO_BASE = "https://zambo.dev"

ITEM = {
    "name": "Agent-procured market dataset (sandbox demo)",
    "sku": "DEMO-DATASET-001",
    "unit_amount": {"currency_code": "USD", "value": "9.99"},
    "quantity": "1",
    "category": "DIGITAL_GOODS",
}


def pp_token(client_id: str, client_secret: str) -> str:
    r = requests.post(
        f"{PAYPAL_BASE}/v1/oauth2/token",
        auth=(client_id, client_secret),
        data={"grant_type": "client_credentials"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["access_token"]


def pp_create_order(token: str) -> dict:
    body = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "reference_id": "agent-order-001",
                "description": "Purchase made by an AI agent on behalf of its buyer",
                "amount": {"currency_code": "USD", "value": "9.99"},
                "items": [ITEM],
            }
        ],
        "payment_source": {
            "card": {
                "number": "4032031909937015",  # PayPal sandbox test card
                "expiry": "2028-11",
                "name": "Agent Buyer (sandbox)",
                "billing_address": {
                    "address_line_1": "1259 New York Ave",
                    "admin_area_2": "Dunedin",
                    "admin_area_1": "FL",
                    "postal_code": "34698",
                    "country_code": "US",
                },
            }
        },
    }
    r = requests.post(
        f"{PAYPAL_BASE}/v2/checkout/orders",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json=body,
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def pp_capture_order(token: str, order_id: str) -> dict:
    r = requests.post(
        f"{PAYPAL_BASE}/v2/checkout/orders/{order_id}/capture",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


class Zambo:
    """Minimal Zambo MCP client. One _session_id binds the calls into a job."""

    def __init__(self, caller: str):
        self.caller = caller
        self.session_id = "paypal-demo-" + uuid.uuid4().hex
        self.s = requests.Session()
        self.s.headers.update({"Content-Type": "application/json"})
        self._id = 0

    def call(self, tool: str, args: dict) -> dict:
        self._id += 1
        payload = {
            "jsonrpc": "2.0",
            "id": self._id,
            "method": "tools/call",
            "params": {"name": tool, "arguments": {
                **args, "_session_id": self.session_id, "_caller_id": self.caller}},
        }
        r = self.s.post(f"{ZAMBO_BASE}/mcp", json=payload, timeout=60)
        r.raise_for_status()
        out = r.json()
        if "error" in out:
            raise RuntimeError(f"Zambo {tool} error: {out['error']}")
        result = out.get("result", {})
        if result.get("isError"):
            raise RuntimeError(f"Zambo {tool} rejected: {json.dumps(result)[:400]}")
        sc = result.get("structuredContent")
        if isinstance(sc, dict):
            return sc
        text = "".join(b.get("text", "") for b in result.get("content", [])
                       if b.get("type") == "text")
        try:
            return json.loads(text) if text else {}
        except json.JSONDecodeError:
            return {"raw": text}

    def journal(self, action: str, metadata: dict) -> dict:
        return self.call("journal_log", {
            "job_id": self.session_id,
            "tool_name": action,
            "executor_identity": self.caller,
            "external_executor": "PayPal Sandbox (Orders API)",
            "metadata": metadata,
        })


def receipt_url_of(resp: dict) -> str:
    urls = resp.get("urls") or {}
    if urls.get("receipt_url"):
        return urls["receipt_url"]
    ids = resp.get("ids") or {}
    rid = ids.get("receipt_id") or resp.get("receipt_id")
    return f"{ZAMBO_BASE}/run/{rid}" if rid else "(no receipt id in response)"


def main() -> int:
    simulate = "--simulate-paypal" in sys.argv
    client_id = os.environ.get("PAYPAL_CLIENT_ID")
    client_secret = os.environ.get("PAYPAL_CLIENT_SECRET")
    if not simulate and (not client_id or not client_secret):
        print("Set PAYPAL_CLIENT_ID and PAYPAL_CLIENT_SECRET (sandbox) first,")
        print("or run with --simulate-paypal to rehearse the flow with a clearly")
        print("labeled simulated PayPal leg (the Zambo job and receipt stay real).")
        return 2

    caller = f"paypal-agent-{uuid.uuid4().hex[:8]}"
    z = Zambo(caller)
    print(f"[zambo] caller: {caller}")
    print(f"[zambo] job session: {z.session_id}")

    if simulate:
        order_id = "SIMULATED-ORDER-" + uuid.uuid4().hex[:10].upper()
        capture_id = "SIMULATED-CAPTURE-" + uuid.uuid4().hex[:10].upper()
        amount, status = "9.99 USD", "SIMULATED"
        print(f"[paypal] SIMULATED order created: {order_id}")
        r1 = z.journal("paypal_order_create", {"order_id": order_id, "simulated": True,
                                               "status": "CREATED (simulated)"})
        print(f"[zambo] journaled order, receipt: {receipt_url_of(r1)}")
        print(f"[paypal] SIMULATED capture: {capture_id} amount={amount}")
        r2 = z.journal("paypal_capture", {"capture_id": capture_id, "amount": amount,
                                          "item": ITEM["name"], "simulated": True})
        print(f"[zambo] journaled capture, receipt: {receipt_url_of(r2)}")
        summary = (f"REHEARSAL RUN: the PayPal leg was simulated locally (no sandbox "
                   f"credentials supplied); the Zambo job and this AER-1 receipt are real. "
                   f"Simulated purchase: '{ITEM['name']}' for {amount}, order {order_id}, "
                   f"capture {capture_id}. Run demo.py with PayPal sandbox credentials to "
                   f"bind a live capture the same way.")
    else:
        token = pp_token(client_id, client_secret)
        print("[paypal] sandbox OAuth token acquired")

        order = pp_create_order(token)
        order_id = order["id"]
        print(f"[paypal] order created: {order_id} status={order.get('status')}")
        r1 = z.journal("paypal_order_create", {"order_id": order_id,
                                               "status": order.get("status")})
        print(f"[zambo] journaled order, receipt: {receipt_url_of(r1)}")

        capture = pp_capture_order(token, order_id)
        cap = capture["purchase_units"][0]["payments"]["captures"][0]
        capture_id = cap["id"]
        amount = cap["amount"]["value"] + " " + cap["amount"]["currency_code"]
        status = cap.get("status")
        print(f"[paypal] captured: {capture_id} amount={amount} status={status}")
        r2 = z.journal("paypal_capture", {"capture_id": capture_id, "amount": amount,
                                          "item": ITEM["name"], "status": status})
        print(f"[zambo] journaled capture, receipt: {receipt_url_of(r2)}")
        summary = (f"Agent bought '{ITEM['name']}' for {amount} via PayPal Sandbox. "
                   f"Order {order_id}, capture {capture_id}. This AER-1 receipt binds the "
                   f"PayPal capture to the job record, so the buyer can verify what the "
                   f"agent bought, from whom, and what was delivered.")

    wrap = z.call("handover", {
        "summary": summary,
        "goal": "Prove what the purchasing agent bought, with a record a stranger can verify",
        "recipient": "The buyer",
        "recipient_type": "human",
        "next_steps": [
            "Open the receipt link and confirm the capture id and amount match the PayPal record.",
            "Keep the receipt with the order paperwork; verification stays free.",
        ],
    })
    print(f"[zambo] job wrapped. Receipt: {receipt_url_of(wrap)}")
    print(json.dumps({"order_id": order_id, "capture_id": capture_id, "amount": amount,
                      "receipt_url": receipt_url_of(wrap),
                      "simulated_paypal_leg": simulate}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except requests.HTTPError as e:
        print(f"HTTP error from {e.request.url if e.request else 'upstream'}: {e}", file=sys.stderr)
        print("Check the sandbox credentials and that the Sandbox (not Live) "
              "endpoint is being used.", file=sys.stderr)
        sys.exit(3)
    except RuntimeError as e:
        print(f"Zambo error: {e}", file=sys.stderr)
        sys.exit(4)
