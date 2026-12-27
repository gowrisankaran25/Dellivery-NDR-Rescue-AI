# Architecture

```text
Dellivery TMS (NDR + Shipment API)
          | polling / future webhook
          v
 FastAPI TMS Client ---- retry / pacing / pagination
          |
          v
 Conversation Orchestrator ---- language detection / safe intent router
          |                                  |
          v                                  v
 WhatsApp-style web chat              allow-listed action
          |                                  |
          +---------------------> TMS write-back (Idempotency-Key)
                                             |
                       SQLite/PostgreSQL <---+
                       messages / events / writeback ledger
                                |
                                v
                      React-style operations UI
```

## Reliability
- Every TMS write carries a deterministic idempotency key based on AWB, action and conversation.
- Retries are bounded; 429 honors Retry-After; 5xx uses exponential backoff.
- TMS reads are paginated and client requests are paced below 30/minute.
- Persist a write ledger and timeline. For production, reconcile remote shipment state after ambiguous timeouts and use a durable job/outbox worker.

## Safety
- Mask phone numbers, email addresses and PIN codes in persisted chat text and logs.
- STOP triggers TMS opt-out and local opt-out state.
- Agent actions are allow-listed; no refund/discount commitments.
- Human takeover disables automated responses.
