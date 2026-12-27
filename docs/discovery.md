# Discovery Note — Dellivery NDR Rescue AI

## Users
- **Customer/recipient:** needs a clear, low-friction way to explain why delivery failed and choose a safe next action in their language.
- **Operations agent:** monitors NDRs, reviews uncertain cases, takes over conversations and resolves exceptions.
- **Brand operations manager:** configures permitted actions and measures recovery, RTO and cost.
- **Dellivery TMS:** system of record for shipment state, NDR, reattempt, address, payment mode and RTO.

## Current workflow
A delivery attempt fails and creates an NDR. Operations staff manually call the recipient, interpret the reason, collect a new slot/address/payment preference, then update the TMS. Calls are time-consuming, inconsistent across languages and hard to audit. Unreachable customers may receive no follow-up and shipments progress to RTO.

## Pilot scope
1. Ingest open NDRs through paginated TMS API (polling for pilot; webhook-ready boundary).
2. Start a conversation for each NDR and support English, Hindi, Hinglish and Tamil.
3. Collect reattempt slot, corrected address with serviceability check, prepaid preference, refusal and opt-out.
4. Write outcomes to TMS with stable idempotency keys, retry/backoff and event timeline.
5. Provide an operations dashboard, conversation history, human takeover and core metrics.
6. Send at most one reminder to active, non-opted-out conversations via a scheduled worker.

## Non-scope
Actual payment collection, refund/discount promises, guaranteed delivery windows, carrier route optimization, unrestricted address edits, production WhatsApp Business approval and autonomous resolution of ambiguous/high-risk cases.

## Success metrics
- **RTO rate:** RTO shipments / total dispatched shipments, compared with matched baseline and control.
- **Re-attempt success:** successfully delivered reattempts / reattempts scheduled.
- **Rescue rate:** NDR shipments resolved to a non-RTO outcome / eligible NDR shipments.
- **Contact rate:** customers reached / eligible NDR shipments.
- **Time to resolve:** median time from NDR creation to confirmed TMS outcome.
- **Safety/quality:** opt-out compliance, duplicate writes, address rejection rate, human escalation rate and language-specific outcome accuracy.

## Risks and mitigations
- **Lost TMS write response:** reuse one deterministic Idempotency-Key per shipment/action/conversation; reconcile shipment state before retry where possible.
- **Rate limits / 5xx:** conservative request pacing, Retry-After and bounded exponential backoff.
- **Wrong address / unserviceable PIN:** validate PIN and collect missing fields; escalate ambiguous addresses.
- **LLM hallucination / unsafe promises:** constrain actions to an allow-list; never promise refunds, discounts or guaranteed delivery.
- **PII exposure:** mask phone, email and PIN in logs/prompts; restrict access and retention.
- **Abuse / STOP:** stop automation immediately; persist opt-out and do not send reminders.
- **Language ambiguity:** preserve customer language, use deterministic templates for critical confirmations and route uncertain cases to humans.
- **Pilot representativeness:** run the provided 300-conversation evaluation set and report per-language accuracy before rollout.
