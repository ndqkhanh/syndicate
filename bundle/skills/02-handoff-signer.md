---
name: handoff-signer
description: HMAC-signed handoffs between agents.
---
# Handoff Signer

Every cross-agent handoff is a signed envelope:

```yaml
handoff:
  from_agent: planner
  to_agent: executor
  scope:
    permissions: [read-orders, propose-update-order]
    deadline: 2026-05-09T11:00:00Z
  payload: <opaque>
  sender_signature: <hmac>
  receiver_signature: <hmac>  # filled by receiver on accept
```

`LBL-SYN-HANDOFF-SIG`: handoffs without both signatures are
denied. Receiver counter-signs only after running its own scope
check.

`LBL-SYN-NO-DOWNGRADE`: receiver cannot accept a smaller scope
than the sender promised — the registry rejects downgrades to
prevent silent privilege erosion.
