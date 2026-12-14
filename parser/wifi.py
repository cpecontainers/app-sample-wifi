#!/usr/bin/env python3
"""Turns the raw sections of a WiFi report into stations and channels.

Parsing happens here, where reports are received, not on the gateway: a
new field or a fix needs no change on any gateway. Each parser takes a
section's output as text and returns plain dicts, keeping only what it
recognises; anything else in the output is left for a later parser.

    wifi.py REPORT...     prints one JSON object per report

Python 3 standard library only.
"""

import json
import re
import sys

MAC = r"[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}"


def _ints(text):
    return [int(v) for v in re.findall(r"-?\d+", text)]


def wl_sta_info(text):
    """`wl -i IF sta_info all`: one block per station, each starting with
    "[VER n] STA <mac>:"."""
    stations = []
    blocks = re.split(r"^\[VER \d+\] STA ", text, flags=re.M)[1:]
    for block in blocks:
        st = {"mac": block[:17].lower()}
        lines = [l.strip() for l in block[18:].splitlines()]
        for i, line in enumerate(lines):
            key, sep, val = line.partition(":")
            key = key.strip().lower()
            if line.startswith("chanspec "):
                st["chanspec"] = line.split()[1]
            elif line.startswith("idle "):
                st["idle_s"] = _ints(line)[0]
            elif line.startswith("in network "):
                st["connected_s"] = _ints(line)[0]
            elif key == "auth" and sep:
                st["auth"] = val.strip()
            elif key in ("tx total bytes", "rx data bytes", "tx total pkts sent", "tx pkts retries",
                         "tx pkts retry exhausted", "rx total pkts retried", "tx failures"):
                st[key.replace(" ", "_")] = _ints(val)[0]
            elif key == "per antenna average rssi of rx data frames":
                st["rssi_per_antenna"] = [v for v in _ints(val) if v != 0]
            elif key == "per antenna noise floor":
                st["noise_per_antenna"] = [v for v in _ints(val) if v != 0]
            elif key == "smoothed rssi":
                st["rssi"] = _ints(val)[0]
            elif line in ("tx nrate", "rx nrate") and i + 1 < len(lines):
                st[line.replace(" ", "_")] = lines[i + 1]
            elif line.startswith("rate of last tx pkt"):
                st["tx_rate_kbps"] = _ints(val)[0]
            elif line.startswith("rate of last rx pkt"):
                st["rx_rate_kbps"] = _ints(val)[0]
            elif line.startswith("link bandwidth"):
                st["bandwidth_mhz"] = _ints(line)[0]
            elif line.startswith("Max Rate"):
                st["max_rate_mbps"] = _ints(line)[0]
            elif key == "frequency bands supported":
                st["bands"] = val.split()
        stations.append(st)
    return stations


def wl_chanim(text):
    """`wl -i IF chanim_stats`: a header row and one row per chanspec."""
    rows = [l.split() for l in text.splitlines() if l.strip()]
    head = next((r for r in rows if r and r[0] == "chspec"), None)
    if not head:
        return []
    out = []
    for r in rows[rows.index(head) + 1:]:
        if len(r) == len(head):
            d = dict(zip(head, r))
            out.append({k: (d[k] if k == "chspec" else int(d[k])) for k in d})
    return out


def iw_station_dump(text):
    """`iw dev IF station dump`: "Station <mac> (on IF)" then key: value lines."""
    stations = []
    for block in re.split(r"^Station ", text, flags=re.M)[1:]:
        mac = block[:17].lower()
        st = {"mac": mac}
        for line in block.splitlines()[1:]:
            key, _, val = line.strip().partition(":")
            key, val = key.strip(), val.strip()
            if key == "signal avg":
                st["rssi"] = _ints(val)[0]
            elif key in ("rx bytes", "tx bytes", "tx retries", "tx failed"):
                st[key.replace(" ", "_")] = int(val)
            elif key in ("tx bitrate", "rx bitrate"):
                st[key.replace(" ", "_")] = val
            elif key == "inactive time":
                st["idle_s"] = int(val.split()[0]) // 1000
            elif key == "connected time":
                st["connected_s"] = int(val.split()[0])
        stations.append(st)
    return stations


PARSERS = [
    (re.compile(r"^wl\.sta\.(.+)$"), "stations", wl_sta_info),
    (re.compile(r"^wl\.chanim\.(.+)$"), "channels", wl_chanim),
    (re.compile(r"^iw\.station\.(.+)$"), "stations", iw_station_dump),
]


def parse_sections(sections):
    """Sections as (id, output text). Returns {"stations": [...], "channels": [...]},
    each entry tagged with the interface it came from."""
    out = {"stations": [], "channels": []}
    for sid, text in sections:
        for pattern, kind, fn in PARSERS:
            m = pattern.match(sid)
            if m:
                for entry in fn(text):
                    out[kind].append({"interface": m.group(1), **entry})
    return out


if __name__ == "__main__":
    sys.path.insert(0, ".")
    from receiver import parse  # cpecontainers-receiver.py, saved as receiver.py
    for path in sys.argv[1:]:
        report = parse(open(path, "rb").read())
        sections = [(s["id"], s["output"].decode("utf-8", "replace")) for s in report["sections"]]
        print(json.dumps({"header": report["header"], **parse_sections(sections)}))
