# Repository Instructions (`netplane`)

The Netplane server, its drivers, its web UI and its container images live in
[andaru-project/andaru](https://github.com/andaru-project/andaru) (`cmd/netplane`, `internal/netplane`,
`packaging/netplane`). This repository keeps only what Home Assistant and Python users install from here.

## License Boundary (Strict)

- **AGPL-3.0-or-later** (`LICENSE` at repo root): the Home Assistant add-on manifest (`ha-addon/`, `repository.yaml`).
- **Apache-2.0** (`schema/LICENSE`, `clients/python/LICENSE`, `ha-integration/LICENSE`):
  - `schema/`: OpenAPI / JSON Schema wire contracts.
  - `clients/python/`: Async Python API client library (PyPI-ready for Home Assistant Core).
  - `ha-integration/`: Home Assistant integration (HACS first, upstreamable to Home Assistant Core).
- **Never** copy AGPL-licensed code (Andaru's included) into `schema/`, `clients/python/`, or `ha-integration/`. They
  talk to `netplane` strictly over the documented HTTP/WebSocket wire protocol.
- Every source file must carry an `SPDX-License-Identifier:` header matching its directory's license.
- A wire contract change starts in Andaru's server; `schema/` follows it.

## Safety & Hygiene

- Never commit real credentials, API tokens or private LAN dumps/IPs.
- Client and integration tests run offline.

## Translations (Mandatory)

- Every user-facing text of `ha-integration/` goes through Home Assistant's translations: entity names through
  `_attr_has_entity_name = True` and `_attr_translation_key` (values such as a gateway name through
  `_attr_translation_placeholders`), errors raised to the user through `translation_domain`/`translation_key`,
  config-flow errors and aborts through their keys. Never assign English to `_attr_name` or `name=`, nor pass it as an
  exception message.
- The English texts live in `strings.json` and, identical, in `translations/en.json`.
  `ha-integration/tests/test_translations.py` and hassfest in CI enforce both.
- A unique ID never changes when an entity's name or translation key does: existing entities keep their entity IDs.
- Every option in `ha-addon/config.yaml` has a label in `ha-addon/translations/en.yaml`; CI checks it.
