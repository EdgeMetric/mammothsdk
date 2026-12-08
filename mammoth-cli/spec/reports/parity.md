# Mammoth CLI parity report

Generated from the reviewed manifests. Do not edit by hand.

## OpenAPI snapshot

- Source: `https://release.mammoth.io/api/v2/docs/openapi.json`
- SHA-256: `72c18a1fb7b3600aeee2cdcf309d2ff3fd8452dd2e0f5334b15bf94b7f8f88b2`
- OpenAPI version: `3.1.0`
- Paths: `990`
- Operations: `1283`
- Schemas: `2207`

## Operation dispositions

| Disposition | Count |
|---|---:|
| command | 1212 |
| alias | 2 |
| protocol_only | 23 |
| internal_only | 46 |
| deprecated | 0 |
| server_unavailable | 0 |
| unmapped | 0 |
| **total** | **1283** |

## Public SDK method parity

- Total public methods: `1427`
- With canonical command: `1310`
- Alias of another command: `40`
- Reviewed SDK-only exemptions: `77`

## Command surface

- Canonical + convenience commands: `1384`

### Mutation classes

| Mutation class | Count |
|---|---:|
| read | 586 |
| benign_mutation | 421 |
| reversible_pipeline | 43 |
| destructive | 100 |
| high_impact | 154 |
| external_effect | 80 |

### Acceptance evidence

| Evidence class | Count |
|---|---:|
| contract_only_high_impact | 316 |
| contract_only_no_disposable_fixture | 166 |
| live_disposable_project | 393 |
| live_read_only | 509 |

## Protocol-only operations

- `GET /agents/access/shared-chats/{token}` — Public page of a shared Ask chat, opened by its link token.
- `GET /agents/access/slack/connect` — Browser redirect into Slack's OAuth page.
- `GET /connector-handoff/script/{link_token}` — Link-token page of a NetSuite script hand-off link.
- `GET /connector-handoff/{link_token}` — Link-token page of a connector hand-off link.
- `GET /health` — Health probe, not a user command.
- `GET /unsubscribe` — Email unsubscribe browser link, not an API action.
- `GET /workspaces/{workspace_id}/export-email-files` — Target of the link an email export sends; the reader opens it from the email.
- `GET /workspaces/{workspace_id}/projects/{project_id}/ai/connector-chat/oauth-callback` — OAuth2 authorization-code browser callback.
- `POST /connector-handoff/script/{link_token}/check` — Check button on the script hand-off link page.
- `POST /connector-handoff/{link_token}/key` — Key form on the connector hand-off link page.
- `POST /connector-handoff/{link_token}/sign-in` — Provider sign-in started from the hand-off link page.
- `POST /connector-handoff/{link_token}/sign-in/finish` — OAuth callback of the hand-off link page.
- `POST /dashboards/url/{url}/track-heartbeat` — Published-dashboard viewer telemetry.
- `POST /dashboards/url/{url}/track-view` — Published-dashboard viewer telemetry.
- `POST /dashboards/url/{url}/unlock` — Browser cookie that unlocks a password-protected board.
- `POST /dashboards/v3/{dashboard_id}/source-connect/finish` — OAuth callback the browser returns to after a template-source sign-in.
- `POST /gdpr_hooks/shopify/customers/data_request` — Shopify GDPR privacy webhook.
- `POST /gdpr_hooks/shopify/customers/redact` — Shopify GDPR privacy webhook.
- `POST /gdpr_hooks/shopify/shop/redact` — Shopify GDPR privacy webhook.
- `POST /gdpr_hooks/{integration_name}/deauthorization` — Provider deauthorization callback.
- `POST /subscription/stripe/webhook` — Inbound Stripe provider webhook.
- `POST /workflow-runs/{workflow_id}/{secret}` — Inbound call of a workflow's secret link: other systems POST it with no sign-in; 'workflow link create' makes the link and 'workflow run start' runs it from here.
- `POST /workspaces/{workspace_id}/mm-ue` — Mammoth user-event telemetry ingest (mm-ue).

