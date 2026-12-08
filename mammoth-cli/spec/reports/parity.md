# Mammoth CLI parity report

Generated from the reviewed manifests. Do not edit by hand.

## OpenAPI snapshot

- Source: `https://app.mammoth.io/api/v2/docs/openapi.json`
- SHA-256: `5155a9bc7c6c13e4fa8c2f1dcf2fac0f3a5af656e99401e71113a16720036456`
- OpenAPI version: `3.1.0`
- Paths: `554`
- Operations: `756`
- Schemas: `1432`

## Operation dispositions

| Disposition | Count |
|---|---:|
| command | 706 |
| alias | 2 |
| protocol_only | 11 |
| internal_only | 37 |
| deprecated | 0 |
| server_unavailable | 0 |
| unmapped | 0 |
| **total** | **756** |

## Public SDK method parity

- Total public methods: `1427`
- With canonical command: `1312`
- Alias of another command: `40`
- Reviewed SDK-only exemptions: `75`

## Command surface

- Canonical + convenience commands: `1386`

### Mutation classes

| Mutation class | Count |
|---|---:|
| read | 587 |
| benign_mutation | 422 |
| reversible_pipeline | 43 |
| destructive | 100 |
| high_impact | 154 |
| external_effect | 80 |

### Acceptance evidence

| Evidence class | Count |
|---|---:|
| contract_only_high_impact | 317 |
| contract_only_no_disposable_fixture | 166 |
| live_disposable_project | 393 |
| live_read_only | 510 |

## Protocol-only operations

- `GET /health` — Health probe, not a user command.
- `GET /unsubscribe` — Email unsubscribe browser link, not an API action.
- `GET /workspaces/{workspace_id}/projects/{project_id}/ai/connector-chat/oauth-callback` — OAuth2 authorization-code browser callback.
- `POST /dashboards/url/{url}/track-heartbeat` — Published-dashboard viewer telemetry.
- `POST /dashboards/url/{url}/track-view` — Published-dashboard viewer telemetry.
- `POST /gdpr_hooks/shopify/customers/data_request` — Shopify GDPR privacy webhook.
- `POST /gdpr_hooks/shopify/customers/redact` — Shopify GDPR privacy webhook.
- `POST /gdpr_hooks/shopify/shop/redact` — Shopify GDPR privacy webhook.
- `POST /gdpr_hooks/{integration_name}/deauthorization` — Provider deauthorization callback.
- `POST /subscription/stripe/webhook` — Inbound Stripe provider webhook.
- `POST /workspaces/{workspace_id}/mm-ue` — Mammoth user-event telemetry ingest (mm-ue).

