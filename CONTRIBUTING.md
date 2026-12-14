# Contributing

Recipes for more chipsets, parsers for more of what the tools print, and
results from firmware this has not been run on are welcome. For anything
larger, open an issue first.

```bash
python3 -m unittest discover -s tests
docker run --rm --cap-add NET_ADMIN -v "$PWD:/src:ro" alpine:3.20 sh /src/tests/e2e.sh
```

A recipe command reads and changes nothing, never starts a WiFi scan,
and comes from a public source. A fixture is real output with every MAC
address, SSID and name replaced. Do not describe a vendor's firmware
internals, and do not include an operator's name, a serial number, an
address or a credential anywhere.

The runner is a copy of the one in
[script-template](https://github.com/cpecontainers/script-template);
change it there first.

Pull requests are squash-merged, so the title becomes the commit
subject: `type(area): summary`.
