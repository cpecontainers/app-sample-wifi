import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "parser"))
import wifi  # noqa: E402

FIX = os.path.join(os.path.dirname(__file__), "fixtures")


def fixture(name):
    with open(os.path.join(FIX, name)) as f:
        return f.read()


class Wl(unittest.TestCase):
    def test_sta_info_all(self):
        a, b = wifi.wl_sta_info(fixture("wl-sta-info-all.txt"))
        self.assertEqual(a["mac"], "02:00:00:00:00:01")
        self.assertEqual(a["chanspec"], "100/80")
        self.assertEqual(a["rssi"], -77)
        self.assertEqual(a["rssi_per_antenna"], [-79, -77, -83, -84])
        self.assertEqual(a["tx_pkts_retries"], 1934)
        self.assertEqual(a["tx_nrate"], "he mcs 8 Nss 1 Tx Exp 3 bw80 txbf ldpc 2xLTF GI 0.8us auto")
        self.assertEqual((a["bandwidth_mhz"], a["max_rate_mbps"], a["bands"]), (80, 600, ["5G"]))
        self.assertEqual(a["connected_s"], 6444)
        # Unused antennas read 0 and are left out.
        self.assertEqual(b["rssi_per_antenna"], [-70, -70])
        self.assertEqual(b["tx_pkts_retry_exhausted"], 1)
        self.assertEqual(b["auth"], "WPA2-PSK")

    def test_chanim(self):
        [row] = wifi.wl_chanim(fixture("wl-chanim.txt"))
        self.assertEqual((row["chspec"], row["busy"], row["obss"], row["knoise"]), ("100/80", 3, 2, -93))


class Iw(unittest.TestCase):
    def test_station_dump(self):
        [s] = wifi.iw_station_dump(fixture("iw-station-dump.txt"))
        self.assertEqual((s["mac"], s["rssi"], s["tx_retries"], s["connected_s"]), ("02:00:00:00:01:00", -30, 0, 12))
        self.assertEqual(s["rx_bitrate"], "13.0 MBit/s MCS 8")


class Sections(unittest.TestCase):
    def test_tagged_by_interface(self):
        out = wifi.parse_sections([
            ("wl.sta.wl1", fixture("wl-sta-info-all.txt")),
            ("wl.chanim.wl0", fixture("wl-chanim.txt")),
            ("iw.station.ap0", fixture("iw-station-dump.txt")),
            ("net.dev", "ignored"),
        ])
        self.assertEqual([s["interface"] for s in out["stations"]], ["wl1", "wl1", "ap0"])
        self.assertEqual(out["channels"][0]["interface"], "wl0")


if __name__ == "__main__":
    unittest.main()
