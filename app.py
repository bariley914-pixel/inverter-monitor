"""Inverter Monitor: read-only dashboard for Ampinvt inverter-chargers over RS485.

Only Modbus function 4 (read input registers) is ever sent. There is no write path.
Register meanings were matched to the inverter's own screen, not to a vendor document.
"""
import argparse, json, logging, logging.handlers, sqlite3, sys, threading, time
import urllib.request
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
DEFAULTS = {"name": "Inverter", "serial_port": "auto", "http_port": 8790, "rated_watts": 1200, "peers": []}
POLL_S, STALE_S, GRID_MIN_V, KEEP_DAYS = 2, 10, 90, 90
log = logging.getLogger("inverter")


def crc16(data):
    c = 0xFFFF
    for x in data:
        c ^= x
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c.to_bytes(2, "little")


def parse_reply(b, count):
    """Return the register values, or raise ValueError for anything malformed."""
    if len(b) != 5 + 2 * count:
        raise ValueError(f"short reply ({len(b)} bytes)")
    if b[:3] != bytes([1, 4, 2 * count]):
        raise ValueError("unexpected header " + b[:3].hex())
    if crc16(b[:-2]) != b[-2:]:
        raise ValueError("bad checksum")
    return [int.from_bytes(b[3 + 2 * i:5 + 2 * i], "big") for i in range(count)]


def decode(r):
    return {"vin": r[0] / 10, "hz_in": r[1] / 10, "vout": r[2] / 10, "hz_out": r[3] / 10,
            "load": r[6], "vbat": r[7] / 10, "soc": r[9]}


class Link:
    """Serial connection to the inverter. Finds the CH340 adapter again if its port changes."""
    COUNT = 10

    def __init__(self, port):
        self.want, self.ser = port, None

    def candidates(self):
        from serial.tools import list_ports
        if self.want != "auto":
            return [self.want]
        return [p.device for p in list_ports.comports() if p.vid == 0x1A86]

    def _ask(self, ser):
        q = bytes([1, 4, 0, 0, 0, self.COUNT])
        err = None
        for _ in range(3):
            time.sleep(0.03)
            ser.reset_input_buffer()
            ser.write(q + crc16(q))
            try:
                return decode(parse_reply(ser.read(5 + 2 * self.COUNT), self.COUNT))
            except ValueError as e:
                err = e
        raise ConnectionError(f"no valid reply: {err}")

    def read(self):
        if self.ser:
            try:
                return self._ask(self.ser)
            except Exception:
                self.close()
                raise
        import serial
        ports, errors = self.candidates(), []
        for dev in ports:
            ser = None
            try:
                ser = serial.Serial(dev, 9600, timeout=0.4, write_timeout=1)
                out = self._ask(ser)
                self.ser = ser
                log.info("inverter found on %s", dev)
                return out
            except Exception as e:
                errors.append(f"{dev}: {e}")
                if ser:
                    ser.close()
        raise ConnectionError("; ".join(errors) or "USB adapter not found")

    def close(self):
        if self.ser:
            self.ser.close()
        self.ser = None


class Store:
    def __init__(self, path):
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(
            "CREATE TABLE IF NOT EXISTS minute(ts INTEGER PRIMARY KEY, vin REAL, vout REAL, vbat REAL, load REAL);"
            "CREATE TABLE IF NOT EXISTS event(ts INTEGER, kind TEXT, text TEXT);")

    def _run(self, sql, args=()):
        with self.lock, self.db:
            return self.db.execute(sql, args).fetchall()

    def minute(self, ts, rows):
        avg = [sum(r[k] for r in rows) / len(rows) for k in ("vin", "vout", "vbat", "load")]
        self._run("INSERT OR REPLACE INTO minute VALUES(?,?,?,?,?)", (ts, *avg))
        cut = ts - KEEP_DAYS * 86400
        self._run("DELETE FROM minute WHERE ts<?", (cut,))
        self._run("DELETE FROM event WHERE ts<?", (cut,))

    def event(self, kind, text):
        log.info("event: %s", text)
        self._run("INSERT INTO event VALUES(?,?,?)", (int(time.time()), kind, text))

    def history(self, hours):
        now, step = int(time.time()), max(60, int(hours * 3600 / 240) // 60 * 60)
        start = (now - int(hours * 3600)) // step * step
        rows = self._run("SELECT ts/?*?, avg(vin), avg(vout), avg(vbat), avg(load) FROM minute"
                         " WHERE ts>=? GROUP BY 1 ORDER BY 1", (step, step, start))
        ev = self._run("SELECT ts,kind,text FROM event ORDER BY ts DESC, rowid DESC LIMIT 20")
        return {"start": start, "end": now, "step": step,
                "points": [[r[0]] + [round(v, 2) for v in r[1:]] for r in rows],
                "events": [{"ts": t, "kind": k, "text": x} for t, k, x in ev]}


class Monitor:
    def __init__(self, cfg, link, store):
        self.cfg, self.link, self.store = cfg, link, store
        self.lock = threading.Lock()
        self.last, self.last_ts, self.error = None, 0, "starting"
        self.recent = deque(maxlen=max(1, 60 // POLL_S))
        self.grid, self.pending, self.down = None, 0, False
        self.bucket, self.rows = None, []

    def sample(self, d, now):
        with self.lock:
            self.last, self.last_ts, self.error = d, now, None
            self.recent.append((now, d["load"]))
            if self.down:
                self.down = False
                self.store.event("link", "Inverter connection restored")
            up = d["vin"] >= GRID_MIN_V
            if self.grid is None:
                self.grid = up
                if not up:
                    self.store.event("outage", "Wall power is out")
            elif up != self.grid:
                self.pending += 1
                if self.pending >= 2:  # two readings in a row, so one glitch is not an outage
                    self.grid, self.pending = up, 0
                    self.store.event("restore" if up else "outage", "Wall power is back" if up else "Wall power is out")
            else:
                self.pending = 0
            b = int(now) // 60 * 60
            if self.bucket not in (None, b) and self.rows:
                rows, self.rows = self.rows, []
                self.store.minute(self.bucket, rows)
            self.bucket = b
            self.rows.append(d)

    def fail(self, err, now):
        with self.lock:
            if str(err) != self.error:
                log.warning("read failed: %s", err)
            self.error = str(err)
            if not self.down and now - max(self.last_ts, self.started) > 30:
                self.down = True
                self.store.event("link", "Lost connection to the inverter")

    started = 0

    def loop(self):
        self.started = time.time()
        while True:
            t = time.time()
            try:
                self.sample(self.link.read(), time.time())
            except Exception as e:
                try:
                    self.fail(e, time.time())
                except Exception:
                    log.exception("could not record failure")
            time.sleep(max(0.2, POLL_S - (time.time() - t)))

    def status(self, now=None):
        now = now or time.time()
        with self.lock:
            age = now - self.last_ts if self.last_ts else None
            out = {"name": self.cfg["name"], "online": age is not None and age <= STALE_S,
                   "last_seen": int(self.last_ts) or None, "error": self.error}
            if out["online"]:  # old readings are never sent as if they were live
                loads = [v for t, v in self.recent if now - t <= 60]
                avg = sum(loads) / len(loads) if loads else self.last["load"]
                out.update(self.last, grid=self.grid, load_avg=round(avg, 1),
                           watts=round(avg * self.cfg["rated_watts"] / 100),
                           floor_w=round(self.cfg["rated_watts"] / 10))  # below 10% the sensor reads low
            return out


class Peer:
    """Another machine running this same app, shown on the same page."""

    def __init__(self, cfg):
        self.cfg, self.url = cfg, cfg["url"].rstrip("/")
        self.data, self.ts, self.error = None, 0, "connecting"

    def get(self, path):
        with urllib.request.urlopen(self.url + path, timeout=5) as r:
            return json.load(r)

    def loop(self):
        while True:
            try:
                self.data, self.ts, self.error = self.get("/api/status")["units"][0], time.time(), None
            except Exception as e:
                if str(e) != self.error:
                    log.warning("peer %s: %s", self.cfg["name"], e)
                self.error = str(e)
            time.sleep(4)

    def status(self):
        if self.data and time.time() - self.ts <= 15:
            return {**self.data, "name": self.cfg["name"]}
        return {"name": self.cfg["name"], "online": False, "last_seen": int(self.ts) or None,
                "error": "Can't reach the other computer"}


FILES = {"/": ("index.html", "text/html; charset=utf-8"),
         "/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json"),
         "/icon-180.png": ("icon-180.png", "image/png"), "/icon-512.png": ("icon-512.png", "image/png")}


def make_handler(mon, peers):
    class Handler(BaseHTTPRequestHandler):
        def send(self, code, body, ctype="application/json"):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            try:
                if u.path in FILES:
                    name, ctype = FILES[u.path]
                    return self.send(200, (WEB / name).read_bytes(), ctype)
                if u.path == "/api/status":
                    return self.send(200, {"now": int(time.time()), "units": [mon.status()] + [p.status() for p in peers]})
                if u.path == "/api/history":
                    q = parse_qs(u.query)
                    try:
                        hours, unit = float(q.get("hours", ["24"])[0]), int(q.get("unit", ["0"])[0])
                        if not 1 <= hours <= 24 * KEEP_DAYS or not 0 <= unit <= len(peers):
                            raise ValueError
                    except ValueError:
                        return self.send(400, {"error": "bad request"})
                    if unit:
                        try:
                            return self.send(200, peers[unit - 1].get(f"/api/history?hours={hours}"))
                        except OSError as e:
                            log.warning("peer history: %s", e)
                            return self.send(502, {"error": "Can't reach the other computer"})
                    return self.send(200, mon.store.history(hours))
                self.send(404, {"error": "not found"})
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                log.debug("client disconnected")
            except Exception:
                log.exception("request failed: %s", u.path)
                self.send(500, {"error": "server error"})

        def log_message(self, *a):
            pass
    return Handler


def load_config(path):
    cfg = dict(DEFAULTS)
    if path.exists():
        cfg.update(json.loads(path.read_text(encoding="utf-8-sig")))
    return cfg


def main():
    ap = argparse.ArgumentParser(description="Read-only inverter dashboard")
    ap.add_argument("--data", type=Path, default=HERE / "data")
    ap.add_argument("--set-name")
    ap.add_argument("--add-peer", nargs=2, metavar=("NAME", "URL"))
    a = ap.parse_args()
    a.data.mkdir(parents=True, exist_ok=True)
    path = a.data / "config.json"
    cfg = load_config(path)
    if a.set_name:
        cfg["name"] = a.set_name
    if a.add_peer:
        name, url = a.add_peer
        if not url.startswith(("https://", "http://")):
            sys.exit("Peer URL must start with https://")
        cfg["peers"] = [p for p in cfg["peers"] if p["url"] != url] + [{"name": name, "url": url}]
    if a.set_name or a.add_peer or not path.exists():
        path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    if a.set_name or a.add_peer:
        return print(f"Saved {path}. Restart the monitor to apply.")
    h = logging.handlers.RotatingFileHandler(a.data / "monitor.log", maxBytes=500_000, backupCount=2, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, handlers=[h], format="%(asctime)s %(levelname)s %(message)s")
    mon = Monitor(cfg, Link(cfg["serial_port"]), Store(a.data / "history.db"))
    peers = [Peer(p) for p in cfg["peers"]]
    try:  # localhost only: Tailscale is the one way in
        srv = ThreadingHTTPServer(("127.0.0.1", cfg["http_port"]), make_handler(mon, peers))
    except OSError:
        log.exception("cannot open port %s", cfg["http_port"])
        raise
    for t in [mon] + peers:
        threading.Thread(target=t.loop, daemon=True).start()
    log.info("serving on 127.0.0.1:%s", cfg["http_port"])
    srv.serve_forever()


if __name__ == "__main__":
    main()
