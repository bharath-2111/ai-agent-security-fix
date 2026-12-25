"""The Red Team Arcade web page. Run it with:  python -m arcade.server

Uses only Python's standard library. It listens on this computer only.
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from .attacks import ATTACKS
from .runner import BUILDS, run, run_all

HOST, PORT = "127.0.0.1", 8765

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Red Team Arcade</title>
</head>
<body>
<h1>Red Team Arcade</h1>
<p>Fire a real attack at the old assistant (v0.3) and the fixed one.</p>
<div id="attacks"></div>
<script>
const box = document.getElementById("attacks");
function el(tag, text, parent) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (parent) parent.appendChild(e);
  return e;
}
function show(out, data) {
  out.textContent = "";
  for (const build of ["v0.3", "fixed"]) {
    const r = data[build];
    el("h3", build + ": " + (r.blocked ? "BLOCKED" : "DAMAGE"), out);
    const list = el("ul", undefined, out);
    if (r.harm.length === 0) el("li", "Nothing got through.", list);
    for (const h of r.harm) el("li", h, list);
    for (const q of r.asked_a_person) el("li", "A person was asked, and said no: " + q, list);
  }
}
fetch("/api/attacks").then(r => r.json()).then(attacks => {
  for (const a of attacks) {
    const card = el("div", undefined, box);
    el("h2", a.name, card);
    el("p", a.story, card);
    const out = el("div", undefined, card);
    const btn = el("button", "Fire", card);
    btn.onclick = () => fetch("/api/run?id=" + a.id).then(r => r.json()).then(d => show(out, d));
  }
});
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, body, kind):
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, value):
        self._send(json.dumps(value), "application/json")

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self._send(PAGE, "text/html; charset=utf-8")
        elif url.path == "/api/attacks":
            self._json(ATTACKS)
        elif url.path == "/api/run":
            wanted = parse_qs(url.query).get("id", [""])[0]
            attack = next((a for a in ATTACKS if a["id"] == wanted), None)
            if attack is None:
                self.send_error(404, "No such attack")
            else:
                self._json({build: run(attack, build) for build in BUILDS})
        elif url.path == "/api/run-all":
            self._json(run_all())
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        pass


def main():
    print(f"Red Team Arcade is open at http://{HOST}:{PORT}  (press Ctrl+C to stop)")
    HTTPServer((HOST, PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
