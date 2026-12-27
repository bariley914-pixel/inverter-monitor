import tempfile, unittest
from pathlib import Path
import app

def frame(regs):
    b = bytes([1, 4, 2 * len(regs)]) + b"".join(r.to_bytes(2, "big") for r in regs)
    return b + app.crc16(b)

GOOD = [1220, 600, 1220, 600, 10, 122, 14, 142, 0, 100]
def reading(vin=122.0): return {**app.decode(GOOD), "vin": vin}

class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = app.Store(Path(self.tmp.name) / "t.db")
        self.m = app.Monitor(dict(app.DEFAULTS), None, self.store)
    def tearDown(self):
        self.store.db.close(); self.tmp.cleanup()
    def kinds(self): return [e["kind"] for e in self.store.history(1)["events"]][::-1]

    def test_real_captured_reply(self):
        self.assertEqual(app.parse_reply(bytes.fromhex("01040204CE3A64"), 1), [1230])
    def test_bad_frames_rejected(self):
        g = frame(GOOD)
        for b in (b"", g[:-1], g[:-1] + bytes([g[-1] ^ 1]), bytes([2]) + g[1:], bytes.fromhex("018402C2C1")):
            with self.assertRaises(ValueError): app.parse_reply(b, 10)
    def test_outage_needs_two_readings(self):
        for i, v in enumerate([122, 0, 122, 0, 0, 122, 122]): self.m.sample(reading(v), 1000 + i)
        self.assertEqual(self.kinds(), ["outage", "restore"])
    def test_stale_reading_never_shown_as_live(self):
        self.m.sample(reading(), 1000)
        self.assertTrue(self.m.status(1005)["online"])
        s = self.m.status(1011)
        self.assertFalse(s["online"]); self.assertNotIn("vbat", s); self.assertNotIn("grid", s)
    def test_link_loss_logged_once(self):
        self.m.started = 1000
        for t in (1010, 1031, 1040): self.m.fail("gone", t)
        self.m.sample(reading(), 1050)
        self.assertEqual(self.kinds(), ["link", "link"])
    def test_only_read_function_sent(self):
        sent = []
        class S:
            def reset_input_buffer(s): pass
            def write(s, b): sent.append(b)
            def read(s, n): return frame(GOOD)
        self.assertEqual(app.Link("x")._ask(S())["vbat"], 14.2)
        self.assertEqual({b[1] for b in sent}, {4})
    def test_dead_peer_is_offline(self):
        self.assertFalse(app.Peer({"name": "p", "url": "https://x"}).status()["online"])

if __name__ == "__main__": unittest.main()
