# app-sample-wifi

A sample app from [cpecontainers](https://github.com/cpecontainers) for
gateways with no app runtime: closed vendor firmware where an app has a
shell, an HTTP client and the chipset's own tools. It collects each WiFi
client's signal, rates, retries and traffic, and each radio's channel
load, and sends it home as the tools printed it. The parsing happens
where it is received.

It is built from
[script-template](https://github.com/cpecontainers/script-template),
which has the loader a vendor builds into firmware, the ISP's release
tool and the receiver. Read
[Apps on gateways with no app runtime](https://cpecontainers.io/guides/legacy/)
for how it reaches a gateway.

## Recipes

One recipe per WiFi driver family. The ISP names the one that fits a
model in its signed manifest.

| Recipe | Driver | Collects |
|---|---|---|
| `nl80211` | Drivers that use the kernel's nl80211, through `iw` | Per interface: `station dump`, `survey dump`, `info`; per gateway: `iw phy`, `iw reg get` |
| `broadcom-wl` | Broadcom, through the driver's `wl` tool | Per SSID interface: `sta_info all`, `assoclist`, `status`; per radio (`wl0`, `wl1`): `chanspec`, `noise`, `chanim_stats`, `counters` |

Both also read `/proc/net/dev`. Every command reads; none changes the
gateway or starts a scan.

## The parser

`parser/wifi.py` turns a report's sections into stations and channels,
each tagged with its interface: signal (smoothed and per antenna), noise
floor, last transmit and receive rate, retries and retry failures, bytes,
time connected and idle, bandwidth and bands for a station; and for a
Broadcom radio, `chanim_stats`' busy, idle, interference and noise
figures. It reads only what it recognises, so a firmware that prints
more is not refused. Its input is a report read by script-template's
receiver.

## Seen working

- `nl80211`: on OpenWrt 24.10.8, emulated in
  [cpe-labs](https://github.com/ispx-limited/cpe-labs), with two virtual
  radios, an access point and a client associated to it. The record is
  in `compatibility.yaml`.
- `broadcom-wl`: on a gateway with Broadcom's BCA 17.10 WiFi driver
  (armv7, Linux 4.19), the released app and recipe run by hand: every
  command on two radios and five SSID interfaces returned, 2.4 MB
  resident. The loader was not run there. In CI, the runner under busybox
  against dummy `wl*` interfaces and a stand-in `wl`, the report parsed
  into stations and channels.

## Limitations

- **Raw output is personal data.** It holds the MAC addresses of the
  devices in the home. Pseudonymise them where the reports are received,
  before they go anywhere else.
- **`broadcom-wl` needs `sta_info all`**, which lists every client in one
  call. A `wl` that does not have it returns an error in that section,
  and the per-client data is missing.
- **Interfaces are found once**, when the app starts: by
  `/sys/class/net/*/phy80211` for `nl80211`, and by the names `wl*` for
  Broadcom. An interface added later is read after the app restarts.
