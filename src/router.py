#!/usr/bin/env python3
"""MD Router — routes .md file opens to the right app based on path."""

import sys, json, os, subprocess, urllib.parse, threading
from http.server import BaseHTTPRequestHandler
import socketserver

CONFIG_PATH = os.path.expanduser("~/Library/Application Support/md-router/config.json")
DEFAULT_CONFIG = {
    "routes": [],
    "default_app": ""
}

# ── Config ───────────────────────────────────────────────────────────────────

def load_config():
    try:
        with open(CONFIG_PATH) as f:
            return json.load(f)
    except Exception:
        return dict(DEFAULT_CONFIG)

def save_config(config):
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2)

# ── Routing ──────────────────────────────────────────────────────────────────

def notify(msg):
    subprocess.run(["osascript", "-e",
        f'display notification "{msg}" with title "MD Router"'])

def open_with(app_name, filepath):
    r = subprocess.run(["open", "-a", app_name, filepath], capture_output=True)
    if r.returncode != 0:
        notify(f'App not found: "{app_name}"')

def route_file(filepath):
    config = load_config()
    for route in config["routes"]:
        rpath = route["path"].rstrip("/")
        if filepath == rpath or filepath.startswith(rpath + "/"):
            if route.get("app") == "obsidian":
                rel = filepath[len(rpath) + 1:]
                if rel.endswith(".md"):
                    rel = rel[:-3]
                enc = urllib.parse.quote(rel, safe="/")
                vault = urllib.parse.quote(route.get("vault", ""), safe="")
                subprocess.run(["open", f"obsidian://open?vault={vault}&file={enc}"])
            else:
                app_name = route.get("app_name", "")
                if app_name:
                    open_with(app_name, filepath)
                else:
                    subprocess.run(["open", filepath])
            return
    default_app = config.get("default_app", "")
    if default_app:
        open_with(default_app, filepath)
    else:
        subprocess.run(["open", filepath])

# ── Settings UI (browser-based, no external deps) ────────────────────────────

HTML = r"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8"><title>MD Router</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,sans-serif;background:#f5f5f7;min-height:100vh;display:flex;align-items:flex-start;justify-content:center;padding:40px 20px}
.card{background:#fff;border-radius:16px;padding:28px 32px;width:100%;max-width:640px;box-shadow:0 2px 12px rgba(0,0,0,.08)}
h1{font-size:20px;font-weight:700;margin-bottom:2px}
.sub{color:#6e6e73;font-size:13px;margin-bottom:24px}
h2{font-size:11px;font-weight:600;color:#6e6e73;text-transform:uppercase;letter-spacing:.6px;margin-bottom:10px}
table{width:100%;border-collapse:collapse;border:1px solid #e5e5ea;border-radius:10px;overflow:hidden;margin-bottom:10px}
th{background:#f5f5f7;font-size:11px;font-weight:600;color:#6e6e73;padding:8px 14px;text-align:left;border-bottom:1px solid #e5e5ea}
td{font-size:13px;padding:11px 14px;border-bottom:1px solid #f2f2f7}
tr:last-child td{border-bottom:none}
.pcell{font-family:'SF Mono',Menlo,monospace;font-size:12px;color:#3a3a3c;max-width:340px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.del{background:none;border:none;color:#ff3b30;font-size:20px;line-height:1;cursor:pointer;padding:0 4px}
.del:hover{opacity:.7}
.empty{text-align:center;color:#aaa;font-style:italic;padding:20px}
.add-btn{background:#f5f5f7;border:1px solid #e5e5ea;border-radius:8px;padding:7px 16px;font-size:13px;cursor:pointer;margin-bottom:24px}
.add-btn:hover{background:#e5e5ea}
.add-form{display:none;background:#f9f9fb;border:1px solid #e5e5ea;border-radius:12px;padding:18px;margin-bottom:24px}
.field{margin-bottom:14px}
.field>label{display:block;font-size:11px;font-weight:600;color:#6e6e73;text-transform:uppercase;letter-spacing:.5px;margin-bottom:5px}
.path-row{display:flex;gap:8px}
.path-row input{flex:1}
input[type=text]{width:100%;padding:7px 10px;border:1px solid #d2d2d7;border-radius:8px;font-size:13px;font-family:inherit}
input[type=text]:focus{outline:none;border-color:#0071e3;box-shadow:0 0 0 3px rgba(0,113,227,.15)}
.radios{display:flex;gap:20px}
.radios label{display:flex;align-items:center;gap:6px;font-size:13px;cursor:pointer}
.sub-field{margin-top:10px}
.form-btns{display:flex;gap:8px;justify-content:flex-end;margin-top:16px}
hr{border:none;border-top:1px solid #e5e5ea;margin:4px 0 24px}
.hint{font-size:12px;color:#6e6e73;margin-top:5px}
.bottom{display:flex;justify-content:flex-end;gap:8px;margin-top:28px;padding-top:20px;border-top:1px solid #e5e5ea}
.btn{border-radius:8px;padding:8px 20px;font-size:14px;cursor:pointer;border:none;font-family:inherit}
.btn-ghost{background:#f5f5f7;border:1px solid #e5e5ea;color:#1d1d1f}
.btn-ghost:hover{background:#e5e5ea}
.btn-primary{background:#0071e3;color:#fff}
.btn-primary:hover{background:#0060c0}
.browse-btn{background:#f5f5f7;border:1px solid #d2d2d7;border-radius:8px;padding:7px 12px;font-size:13px;cursor:pointer;white-space:nowrap}
.browse-btn:hover{background:#e5e5ea}
.app-row{display:flex;align-items:center;gap:10px}
.app-display{font-size:13px;color:#1d1d1f;background:#f5f5f7;border:1px solid #e5e5ea;border-radius:8px;padding:7px 14px;min-width:200px}
.app-display.empty{color:#aaa;font-style:italic}
.toast{display:none;position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#1d1d1f;color:#fff;padding:10px 22px;border-radius:20px;font-size:14px}
</style></head>
<body><div class="card">
<h1>MD Router</h1>
<p class="sub">Routes .md file clicks to the right app based on path.</p>

<h2>Path Routes</h2>
<table><thead><tr><th>Path</th><th>App</th><th style="width:40px"></th></tr></thead>
<tbody id="tb"></tbody></table>
<button class="add-btn" onclick="toggleAdd()">+ Add Route</button>

<div class="add-form" id="addForm">
  <div class="field"><label>Path</label>
    <div class="path-row">
      <input type="text" id="newPath" placeholder="/Users/you/Documents/vault">
      <button class="browse-btn" onclick="browsePath()">Browse…</button>
    </div>
  </div>
  <div class="field"><label>Open With</label>
    <div class="radios">
      <label><input type="radio" name="appType" value="obsidian" checked onchange="toggleType()"> Obsidian</label>
      <label><input type="radio" name="appType" value="other" onchange="toggleType()"> Other App</label>
    </div>
  </div>
  <div class="sub-field" id="obsField">
    <div class="field"><label>Vault Name</label>
      <input type="text" id="vaultName" placeholder="my-vault">
    </div>
  </div>
  <div class="sub-field" id="otherField" style="display:none">
    <div class="field"><label>App</label>
      <div class="app-row">
        <div class="app-display empty" id="otherAppDisplay">—</div>
        <button class="browse-btn" onclick="pickApp('other')">Choose App…</button>
      </div>
      <input type="hidden" id="appName" value="">
    </div>
  </div>
  <div class="form-btns">
    <button class="btn btn-ghost" onclick="toggleAdd()">Cancel</button>
    <button class="btn btn-primary" onclick="addRoute()">Add</button>
  </div>
</div>

<hr>
<h2>Default App</h2>
<p class="hint" style="margin-bottom:8px">For .md files that don't match any path above:</p>
<div class="app-row">
  <div class="app-display empty" id="defaultAppDisplay">—</div>
  <button class="browse-btn" onclick="pickApp('default')">Choose App…</button>
</div>
<input type="hidden" id="defaultApp" value="">

<div class="bottom">
  <button class="btn btn-ghost" onclick="cancel()">Cancel</button>
  <button class="btn btn-primary" onclick="save()">Save</button>
</div>
</div>
<div class="toast" id="toast">Settings saved</div>
<script>
let routes=ROUTES_JSON;
const initDefault=DEFAULT_APP_JSON;
setAppDisplay("defaultAppDisplay","defaultApp",initDefault);
render();

function setAppDisplay(displayId,inputId,name){
  const el=document.getElementById(displayId);
  const inp=document.getElementById(inputId);
  if(name){el.textContent=name;el.classList.remove("empty");}
  else{el.textContent="—";el.classList.add("empty");}
  if(inp)inp.value=name||"";
}

function render(){
  const tb=document.getElementById("tb");
  if(!routes.length){tb.innerHTML='<tr><td colspan="3" class="empty">No routes configured</td></tr>';return}
  tb.innerHTML=routes.map((r,i)=>{
    const app=r.app==="obsidian"?`Obsidian <span style="color:#6e6e73">[${r.vault}]</span>`:(r.app_name||"System Default");
    return`<tr><td class="pcell" title="${r.path}">${r.path}</td><td>${app}</td><td><button class="del" onclick="del(${i})">×</button></td></tr>`;
  }).join("");
}
function del(i){routes.splice(i,1);render()}
function toggleAdd(){
  const f=document.getElementById("addForm");
  f.style.display=f.style.display==="block"?"none":"block";
  if(f.style.display==="block")document.getElementById("newPath").focus();
}
function toggleType(){
  const t=document.querySelector('input[name=appType]:checked').value;
  document.getElementById("obsField").style.display=t==="obsidian"?"block":"none";
  document.getElementById("otherField").style.display=t==="other"?"block":"none";
}
async function browsePath(){
  const r=await fetch("/pick-folder");const d=await r.json();
  if(d.path){
    document.getElementById("newPath").value=d.path;
    if(!document.getElementById("vaultName").value)
      document.getElementById("vaultName").value=d.path.split("/").pop();
  }
}
async function pickApp(target){
  const r=await fetch("/pick-app");const d=await r.json();
  if(!d.name)return;
  if(target==="default") setAppDisplay("defaultAppDisplay","defaultApp",d.name);
  else setAppDisplay("otherAppDisplay","appName",d.name);
}
function addRoute(){
  const path=document.getElementById("newPath").value.trim().replace(/\/$/,"");
  if(!path){alert("Path is required.");return}
  const t=document.querySelector('input[name=appType]:checked').value;
  let r={path};
  if(t==="obsidian"){r.app="obsidian";r.vault=document.getElementById("vaultName").value.trim()||path.split("/").pop();}
  else{const a=document.getElementById("appName").value;if(!a){alert("Choose an app first.");return}r.app="other";r.app_name=a;}
  routes.push(r);render();toggleAdd();
  document.getElementById("newPath").value="";document.getElementById("vaultName").value="";
  setAppDisplay("otherAppDisplay","appName","");
}
async function save(){
  const cfg={routes,default_app:document.getElementById("defaultApp").value};
  await fetch("/save",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(cfg)});
  const t=document.getElementById("toast");t.style.display="block";
  setTimeout(()=>{t.style.display="none"},2000);
}
async function cancel(){await fetch("/cancel")}
</script></body></html>"""

def generate_html(config):
    html = HTML.replace("ROUTES_JSON", json.dumps(config.get("routes", [])))
    html = html.replace("DEFAULT_APP_JSON", json.dumps(config.get("default_app", "")))
    return html


def show_settings():
    config = load_config()
    stop_event = threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                self._send(200, "text/html; charset=utf-8", generate_html(config).encode())
            elif self.path == "/pick-folder":
                script = '''try
    set theFolder to choose folder with prompt "Select a folder to route"
    return POSIX path of theFolder
on error number -128
    return ""
end try'''
                res = subprocess.run(
                    ["osascript", "-e", script],
                    capture_output=True, text=True
                )
                path = res.stdout.strip().rstrip("/")
                self._send(200, "application/json", json.dumps({"path": path}).encode())
            elif self.path == "/pick-app":
                script = '''try
    set theApp to choose file with prompt "Choose an application" of type {"com.apple.application-bundle"} default location (POSIX file "/Applications") without invisibles
    return POSIX path of theApp
on error number -128
    return ""
end try'''
                res = subprocess.run(
                    ["osascript", "-e", script],
                    capture_output=True, text=True
                )
                app_path = res.stdout.strip().rstrip("/")
                name = os.path.basename(app_path).removesuffix(".app") if app_path else ""
                self._send(200, "application/json", json.dumps({"name": name}).encode())
            elif self.path == "/cancel":
                self._send(200, "text/plain", b"")
                threading.Timer(0.2, stop_event.set).start()
            else:
                self.send_response(404); self.end_headers()

        def do_POST(self):
            if self.path == "/save":
                length = int(self.headers["Content-Length"])
                new_cfg = json.loads(self.rfile.read(length))
                config.update(new_cfg)
                save_config(config)
                self._send(200, "application/json", b'{"ok":true}')

        def _send(self, code, ctype, body):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    httpd = socketserver.TCPServer(("127.0.0.1", 0), Handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    subprocess.run(["open", f"http://127.0.0.1:{port}/"])

    try:
        stop_event.wait(timeout=3600)
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--open":
        route_file(sys.argv[2])
    else:
        show_settings()
