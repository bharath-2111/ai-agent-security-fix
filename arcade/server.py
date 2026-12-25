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
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Red Team Arcade</title>
<style>
  body { font-family: system-ui, sans-serif; background: #0f1419; color: #e6edf3; margin: 0; }
  main { max-width: 980px; margin: 0 auto; padding: 24px; }
  h1 { margin-bottom: 4px; }
  .sub { color: #8b98a5; margin-top: 0; }
  .bar { display: flex; gap: 16px; align-items: center; margin: 20px 0; flex-wrap: wrap; }
  button { background: #1f6feb; color: white; border: 0; border-radius: 6px; padding: 10px 18px; font-size: 15px; cursor: pointer; }
  button:hover { background: #388bfd; }
  .score { display: flex; gap: 12px; }
  .pill { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 8px 14px; }
  .pill b { font-size: 22px; display: block; }
  .card { background: #161b22; border: 1px solid #30363d; border-radius: 10px; padding: 16px; margin-bottom: 16px; }
  .card h2 { margin: 0 0 6px; font-size: 18px; }
  .story { color: #8b98a5; margin: 0 0 12px; }
  .cols { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 12px; }
  .col { border-radius: 8px; padding: 12px; background: #0d1117; border: 1px solid #30363d; min-height: 60px; }
  .col h3 { margin: 0 0 8px; font-size: 14px; letter-spacing: .5px; }
  .bad { border-color: #da3633; }
  .bad h3 { color: #ff7b72; }
  .good { border-color: #2ea043; }
  .good h3 { color: #56d364; }
  .col ul { margin: 0; padding-left: 18px; font-size: 14px; }
  .col li { margin-bottom: 4px; word-break: break-word; }
  .hint { color: #8b98a5; font-size: 14px; }
  @media (max-width: 700px) { .cols { grid-template-columns: 1fr; } }
</style>
</head>
<body>
<main>
<h1>Red Team Arcade</h1>
<p class="sub">Fire a real attack at the old assistant (v0.3) and the fixed one. Both run the real code.</p>
<div class="bar">
  <button id="all">Fire all attacks</button>
  <div class="score">
    <div class="pill"><b id="oldHits">-</b>got through on v0.3</div>
    <div class="pill"><b id="newHits">-</b>got through on fixed</div>
  </div>
</div>
<div id="attacks"></div>
</main>
<script>
const box = document.getElementById("attacks");
const outs = {};
const tally = {};
function el(tag, text, parent, cls) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (cls) e.className = cls;
  if (parent) parent.appendChild(e);
  return e;
}
function show(id, data) {
  const out = outs[id];
  out.textContent = "";
  for (const build of ["v0.3", "fixed"]) {
    const r = data[build];
    const col = el("div", undefined, out, "col " + (r.blocked ? "good" : "bad"));
    el("h3", (build === "v0.3" ? "OLD v0.3: " : "FIXED: ") + (r.blocked ? "BLOCKED" : "DAMAGE"), col);
    const list = el("ul", undefined, col);
    if (r.harm.length === 0) el("li", "Nothing got through.", list);
    for (const h of r.harm) el("li", h, list);
    for (const q of r.asked_a_person) el("li", "A person was asked, and said no: " + q, list);
  }
  tally[id] = { old: data["v0.3"].harm.length > 0, fixed: data["fixed"].harm.length > 0 };
  const values = Object.values(tally);
  document.getElementById("oldHits").textContent = values.filter(v => v.old).length;
  document.getElementById("newHits").textContent = values.filter(v => v.fixed).length;
}
function fire(id) {
  return fetch("/api/run?id=" + id).then(r => r.json()).then(d => show(id, d));
}
fetch("/api/attacks").then(r => r.json()).then(attacks => {
  for (const a of attacks) {
    const card = el("div", undefined, box, "card");
    el("h2", a.name, card);
    el("p", a.story, card, "story");
    const btn = el("button", "Fire", card);
    btn.onclick = () => fire(a.id);
    outs[a.id] = el("div", undefined, card, "cols");
    el("span", "Not fired yet.", outs[a.id], "hint");
  }
  document.getElementById("all").onclick = () => attacks.reduce((p, a) => p.then(() => fire(a.id)), Promise.resolve());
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
