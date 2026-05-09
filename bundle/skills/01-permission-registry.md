---
name: permission-registry
description: Semantic permission registry — hard-deny default, synonym-aware allow.
---
# Permission Registry

Every action matches against the registry:

```yaml
permission:
  id: read-orders
  intent: read-orders-table
  match_examples:
    - "SELECT * FROM orders"
    - "show me recent orders"
    - "list orders"
  scope:
    roles: [analyst, support]
    audit: required
```

`LBL-SYN-DENY-DEFAULT`: actions with no matching allow rule are
denied. The registry is **append-only**; revocations create
explicit deny rules rather than removing entries.
