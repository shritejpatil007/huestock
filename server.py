"""HueStock: local thread inventory and shade matching. Run: python server.py"""
import colorsys, json, re, sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
DB = ROOT / "huestock.db"

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def setup():
    with connect() as con:
        con.execute("CREATE TABLE IF NOT EXISTS spools(id INTEGER PRIMARY KEY, name TEXT, hex TEXT, qty INTEGER)")
        con.execute("CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, customer TEXT, note TEXT, hex TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")

def lab(code):
    """Convert #RRGGBB to CIELAB (D65)."""
    r, g, b = [int(code[i:i+2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in (r, g, b)]
    x = (.4124 * r + .3576 * g + .1805 * b) / .95047
    y = .2126 * r + .7152 * g + .0722 * b
    z = (.0193 * r + .1192 * g + .9505 * b) / 1.08883
    f = lambda t: t ** (1/3) if t > .008856 else 7.787 * t + 16/116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))

def difference(a, b):
    return sum((p - q) ** 2 for p, q in zip(lab(a), lab(b))) ** .5

def colour(value):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(value)):
        raise ValueError("Enter a colour like #4169E1.")
    return value.upper()

def required(value, label):
    value = str(value).strip()
    if not value:
        raise ValueError(f"Enter the {label}.")
    return value

def shades():
    result = []
    for name, hue, sat in [("Red",0,.75),("Orange",28,.85),("Yellow",50,.85),("Green",130,.55),
                           ("Teal",180,.6),("Blue",220,.7),("Purple",275,.55),("Pink",335,.7)]:
        for i, light in enumerate((.25, .38, .5, .65, .8), 1):
            rgb = colorsys.hls_to_rgb(hue / 360, light, sat)
            result.append({"name": f"{name} {i}", "hex": "#%02X%02X%02X" % tuple(round(v*255) for v in rgb)})
    return result

class Handler(BaseHTTPRequestHandler):
    def send(self, data, status=200, kind="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            return self.send((ROOT / "index.html").read_bytes(), kind="text/html; charset=utf-8")
        with connect() as con:
            if self.path == "/api/data":
                return self.send({
                    "spools": [dict(r) for r in con.execute("SELECT * FROM spools ORDER BY id DESC")],
                    "orders": [dict(r) for r in con.execute("SELECT * FROM orders ORDER BY id DESC")],
                    "shades": shades()})
        self.send({"error": "Not found"}, 404)

    def do_POST(self):
        # Accept only JSON, so other websites cannot post to this local app.
        if self.headers.get("Content-Type") != "application/json":
            return self.send({"error": "Send JSON."}, 415)
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            with connect() as con:
                if self.path == "/api/spools":
                    qty = int(d["qty"])
                    if qty < 1:
                        raise ValueError("Quantity must be at least 1.")
                    con.execute("INSERT INTO spools(name,hex,qty) VALUES(?,?,?)",
                                (required(d["name"], "thread name"), colour(d["hex"]), qty))
                elif self.path == "/api/stock":
                    step = 1 if int(d["step"]) > 0 else -1
                    con.execute("UPDATE spools SET qty=qty+? WHERE id=? AND qty+?>=0", (step, d["id"], step))
                elif self.path == "/api/match":
                    target = colour(d["hex"])
                    found = [dict(r) for r in con.execute("SELECT * FROM spools WHERE qty>0")]
                    for s in found:
                        s["delta"] = round(difference(target, s["hex"]), 1)
                    return self.send(sorted(found, key=lambda s: s["delta"])[:5])
                elif self.path == "/api/orders":
                    con.execute("INSERT INTO orders(customer,note,hex) VALUES(?,?,?)",
                                (required(d["customer"], "customer name"), str(d.get("note", "")), colour(d["hex"])))
                else:
                    return self.send({"error": "Not found"}, 404)
            self.send({"ok": True})
        except (ValueError, KeyError, TypeError) as e:
            self.send({"error": str(e)}, 400)

if __name__ == "__main__":
    setup()
    print("HueStock is running at http://127.0.0.1:8000  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
