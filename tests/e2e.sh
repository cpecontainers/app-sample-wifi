#!/bin/sh
# The runner with the Broadcom recipe under busybox, against dummy wl*
# interfaces and a stand-in wl, and the report parsed as a receiver would.
set -eu
apk add -q python3 iproute2 >/dev/null
for i in wl0 wl0.1 wl1; do ip link add "$i" type dummy; done
install -m 755 /src/tests/stub-wl /usr/local/bin/wl
W=$(mktemp -d); cd "$W"
printf 'recipe /src/recipes/broadcom-wl.recipe\nstate %s/state\nreport http://127.0.0.1:9/\ndevice SN1\ncredential c\n' "$W" > conf
sh /src/runner/runner.sh conf 2>err & P=$!
sleep 8; kill "$P"
cd /src/parser
python3 -I -c '
import sys, json, gzip
sys.path.insert(0, ".")
from receiver import parse
import wifi
raw = open(sys.argv[1], "rb").read()
r = parse(raw)
ids = [s["id"] for s in r["sections"]]
out = wifi.parse_sections([(s["id"], s["output"].decode()) for s in r["sections"]])
need = {"wl.sta.wl0", "wl.sta.wl0.1", "wl.sta.wl1", "wl.chanim.wl0", "wl.chanim.wl1", "net.dev"}
missing = need - set(ids)
assert not missing, f"missing sections {missing}"
assert "wl.chanim.wl0.1" not in ids, "a radio command ran on an SSID interface"
assert len(out["stations"]) == 6 and len(out["channels"]) == 2, out
print("ok:", len(ids), "sections,", len(out["stations"]), "stations,", len(out["channels"]), "channels")
' "$W/state/pending"
