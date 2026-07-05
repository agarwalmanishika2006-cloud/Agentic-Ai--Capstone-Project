# Safety and security boundary

PlantOps Guardian is intentionally read-only.

It may:

- read synthetic telemetry, maintenance history and manuals;
- calculate transparent anomaly evidence;
- retrieve SOP passages;
- prepare a recommendation and work-order draft.

It may not:

- issue a DCS, PLC or equipment command;
- change a setpoint;
- perform isolation or lockout/tagout;
- dispatch maintenance or purchase material;
- silently approve its own high-risk recommendation.

The MCP server exposes only four read tools. `PlantDataService` resolves paths and rejects traversal outside the configured directory. The work-order status is a local report field, not a CMMS transaction.

Production deployment would require site cybersecurity review, authenticated connectors, least-privilege service identities, immutable audit logs, signed approvals, data-retention rules and validation against site engineering standards.

