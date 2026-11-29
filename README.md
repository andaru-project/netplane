# Andaru Netplane

Andaru Netplane is part of the [Andaru Project](https://github.com/andaru-project).

An open, driver-based **network configuration, information, and diagnostics plane** designed to manage heterogeneous networks (OpenWrt/DSA switches and routers, pfSense and OPNsense gateways, UniFi gear, and SNMP v2c/v3 managed switches) from a single fast UI—standalone or directly inside Home Assistant via Ingress.

## Architecture

`netplane` follows the **Frigate / Zigbee2MQTT / Music Assistant** pattern:

1. **Standalone Core + Embedded Web UI**, built in Andaru (Go + React/TypeScript SPA, single static binary/container, embedded SQLite in WAL mode):
   - Capability-based canonical data model (devices, ports, media/SFP DOM, EEE/Flow Control, VLANs, FDB, ARP, LLDP, wireless radios/SSIDs, clients, gateways, DHCP leases).
   - Native API/SSH drivers (**OpenWrt**, **pfSense**, **OPNsense**, **UniFi**) plus a standards-based **SNMP v2c/v3** driver.
   - Cross-vendor L2/L3 topology solver (LLDP + FDB + ARP + wireless associations) and diagnostics: a cross-vendor FDB/MAC/IP lookup (`fdb_lookup`), ping and traceroute run on OpenWrt devices (the account needs LuCI's `luci-mod-network-diagnostics` ACL grant), and ping run on pfSense (REST API v2.7.0 or later, with the `api-v2-diagnostics-ping-post` privilege) and on OPNsense (the `page-diagnostics-ping` privilege). Andaru, UniFi, SNMP and RTLPlayground run no device-side diagnostic, and cable tests are planned.
2. **Home Assistant Add-on with Ingress:**
   - Embeds the full UI directly into the Home Assistant sidebar and Android/iOS Companion Apps with SSO and zero extra exposed ports.
3. **Thin Home Assistant Integration (`ha-integration/`):**
   - Connects to `netplane` over HTTP/WebSocket and exposes only automation-worthy entities (device/WAN health, CPU and PoE draw, SFP optical alarms, `device_tracker` presence; PoE switches and SSID toggles are planned) without entity explosion or Recorder DB bloat.

The server, its drivers, its web UI and its container images are built in
[andaru-project/andaru](https://github.com/andaru-project/andaru) (`cmd/netplane`, `internal/netplane`,
`packaging/netplane`), which publishes `ghcr.io/andaru-project/netplane` (standalone) and
`ghcr.io/andaru-project/netplane-ha` (this add-on's) with each release. Running it standalone is described in
[packaging/netplane/README.md](https://github.com/andaru-project/andaru/blob/main/packaging/netplane/README.md) there.
This repository holds the Home Assistant add-on manifest and the Apache-2.0 clients.

## Drivers

Targets are configured in `netplane.yaml` (in the add-on, `/config/netplane.yaml`; the example config is
[cmd/netplane/netplane.example.yaml](https://github.com/andaru-project/andaru/blob/main/cmd/netplane/netplane.example.yaml)
in Andaru). Secrets the configuration references as `${NAME}` are resolved from environment variables; in the add-on,
set them in its `secrets` option.

Drivers refuse to send credentials to a plain `http://` endpoint unless the target sets `allow_insecure_http: true`
under `settings`. Use `https://` (or a `unix://` socket) where the device supports it.

### OPNsense

The `opnsense` driver reads OPNsense 25.1 or later through its core REST API. Create an API key for a dedicated user and set the `api_key` and `api_secret` secrets. The user needs these privileges. OPNsense grants whole pages, so several also allow changes on that page, as noted:

- **Required:** `Lobby: Dashboard` (identity, uptime, memory, pf states) and `Status: Interfaces` (also allows reloading an interface).
- **Optional, each adding its section:**
  - `Diagnostics: ARP Table` and `Diagnostics: NDP Table`.
  - `System: Gateways` (also allows editing gateways).
  - One of these per DHCP server in use, each of which also allows editing that server: `Services: DHCP: Kea(v4)`, `Services: Dnsmasq DNS/DHCP: Settings`, or `Status: DHCP leases` for ISC dhcpd.
  - `VPN: WireGuard: Status` (25.7 or later; on 25.1 `VPN: WireGuard` grants it, together with WireGuard configuration).
  - `Diagnostics: Ping` for the ping diagnostic.
- **Missing privileges and services:** a section whose privilege is missing, or whose service is not installed, stays empty. Any other failure keeps the section's last data.
- **Ping:** it runs as an OPNsense ping job, which the driver removes afterwards. A user with `System: Deny config write` cannot create the job, and a DNS name is pinged over IPv4.

### RTLPlayground switches

The `rtlplayground` driver is built for the firmware's small 8051 MCU, which keeps one web connection (shared with its web UI), one exporter connection (shared with Prometheus) and four login sessions:

- Enable the exporter on the switch (`prometheus on`). Every poll reads ports, counters, SFP DOM, temperatures and identity from `http://<host>:9100/metrics`, one request, without logging in.
- Optionally set the `password` secret to add LLDP, LAG, the management IP and the forwarding table. The driver then keeps a single login session and refreshes that data every 5 to 15 minutes. The firmware has no TLS, so this also needs `allow_insecure_http: true`.
- Scheduled polls run at most every 30 seconds (a manual poll from the API is not limited), one request at a time, and the driver never calls endpoints that change the switch's state. A wrong password costs one refused login every 2 minutes.
- Limits of the firmware: `/lldp.json` lists only as many neighbours as fit its 2.5 kB reply (about 4 to 5 with long names). The driver's session lives in memory, so each netplane restart takes a new login slot; the old one ages out after the switch's `session_timeout`.

## Home Assistant Add-on

To install the add-on, add `https://github.com/andaru-project/netplane-ha` under Settings → Add-ons → Add-on store →
Repositories, then install Andaru Netplane. Its UI opens through Ingress. Without an `api_token`, the API answers only
Home Assistant's ingress proxy; the integration and any other client need one. `/api/v1/health` answers any client
that reaches the port, with liveness only.

Once you write `/config/netplane.yaml`, it decides instead:

- **Ingress:** set `server.trust_ingress_proxy: true`, as the example config does, or Ingress requests are refused.
- **Token:** the example's `server.api_token_secret: "${NETPLANE_API_TOKEN}"` reads the add-on's `api_token`. Keep it
  with a token set, and remove it without one, or the server refuses to start for a missing secret.

Releasing: Supervisor pulls `ghcr.io/andaru-project/netplane-ha`, which each Andaru release builds and signs, at the
`version` in [ha-addon/config.yaml](ha-addon/config.yaml), and offers whatever the default branch holds. Once an Andaru
release is out, open a pull request that sets `version` to it.

Releasing the Python client: PyPI never accepts a version twice, so only a commit on `main` is published, and the integration asks for a version only once it is on PyPI:

1. Open a pull request that sets `version` in `clients/python/pyproject.toml`, and merge it.
2. Push the tag `client-v<version>` on the merge commit. The [PyPI](.github/workflows/pypi.yml) workflow checks that the tag matches the file and is on `main`, builds and tests the wheel, and publishes it through PyPI trusted publishing. The trusted publisher (workflow `pypi.yml`, environment `pypi`) must be registered on PyPI first.
3. Once the version is on PyPI, open a pull request that sets the `netplane-client==<version>` requirement in `ha-integration/custom_components/netplane/manifest.json`.

The upstreamable Apache-2.0 Home Assistant integration lives in
[ha-integration/custom_components/netplane](ha-integration/custom_components/netplane).

## Licensing

- **HA Add-on manifest:** [GNU Affero General Public License v3.0 or later](LICENSE) (`AGPL-3.0-or-later`), as is the
  server it runs, in Andaru.
- **Wire schemas (`schema/`), Python API client (`clients/python/`), and Home Assistant integration (`ha-integration/`):** [Apache License 2.0](ha-integration/LICENSE) (`Apache-2.0`), keeping the Home Assistant integration cleanly upstreamable to Home Assistant Core.
