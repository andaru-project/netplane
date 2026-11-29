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
