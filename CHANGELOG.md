# Changelog

All notable changes to the `nombaone` Python SDK are documented here. This project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-07-05

Initial release.

### Added

- Synchronous `Nombaone` and asynchronous `AsyncNombaone` clients over one
  `httpx` core, with host derived from the API key prefix.
- The complete resource surface: `customers`, `plans` (+ nested `prices`),
  `prices`, `subscriptions` (+ `schedule`, `dunning`, upcoming invoice, events),
  `invoices`, `coupons`, `payment_methods`, `mandates`, `settlements`,
  `webhook_endpoints` (+ `deliveries`), `events`, `organization` (+ `billing`),
  `metrics`, and `sandbox`.
- Typed `pydantic` v2 response models (camelCase wire ↔ snake_case attributes,
  forward-compatible with unknown fields).
- Cursor pagination with one-page, manual, and auto-iterating access (sync and
  async).
- Money-safety: an `Idempotency-Key` auto-generated per POST and reused across
  automatic retries; full-jitter backoff honoring `Retry-After`.
- Typed exception hierarchy carrying `code`, `hint`, `doc_url`, `fields`, and
  `request_id`.
- Webhook verification helper (`webhooks.construct_event` /
  `verify_signature` / `generate_test_header`), usable without an API key, plus
  the typed event catalog.
- `spec/openapi.json` conformance suite and a live-sandbox integration suite.
