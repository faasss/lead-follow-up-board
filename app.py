import json, os
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

DATA = os.environ.get("DATA_FILE", "leads.json")
SCRIPTS = {
 2: "Hi {name}, just floating this back up — happy to hold a start slot this week if the quote works for you.",
 5: "Hi {name}, quick check-in on the {service} quote. Want me to adjust scope or timing?",
 9: "Hi {name}, last nudge from me — should I close this out, or keep your slot open?",
}
def load():
    try:
        with open(DATA) as f: return json.load(f)
    except Exception:
        return [{"name":"Sample Sam (sample)","service":"Logo design (sample)","amount":450,"sent":str(date.today()-timedelta(days=2)),"status":"open"}]
def save(leads):
    with open(DATA,"w") as f: json.dump(leads,f)
def esc(s): return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")

class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        p=urlparse(self.path).path
        if p=="/health":
            body=b'{"ok":true}'; self.send_response(200); self.send_header("Content-Type","application/json"); self.end_headers(); self.wfile.write(body); return
        leads=load(); today=date.today(); rows=""
        for i,l in enumerate(leads):
            sent=date.fromisoformat(l["sent"]); dues=[sent+timedelta(days=d) for d in (2,5,9)]
            due_today=[d for d,dd in zip((2,5,9),dues) if dd<=today]
            stage=due_today[-1] if due_today and l["status"]=="open" else None
            script=SCRIPTS[stage].format(name=l["name"].split(" (")[0],service=l["service"]) if stage else ""
            rows+=f"<tr><td>{esc(l['name'])}</td><td>{esc(l['service'])}</td><td>${esc(l['amount'])}</td><td>{l['sent']}</td><td>{' / '.join(str(d) for d in dues)}</td><td>{esc(l['status'])}</td><td>{esc(script)}</td><td><form method=post action=/status><input type=hidden name=i value={i}><select name=s><option>open</option><option>replied</option><option>won</option><option>lost</option></select><button>Set</button></form></td></tr>"
        html=f"""<!doctype html><title>Lead Follow-Up Board</title><h1>Lead Follow-Up Board for Freelancers</h1>
<p>Quotes die from silence, not price. Add a lead, follow up on Day 2, Day 5, Day 9.</p>
<form method=post action=/add><input name=name placeholder=Name required> <input name=service placeholder=Service required> <input name=amount type=number placeholder=Quote required> <input name=sent type=date value={today}> <button>Add lead</button></form>
<table border=1 cellpadding=6><tr><th>Name</th><th>Service</th><th>Quote</th><th>Sent</th><th>Day 2/5/9</th><th>Status</th><th>Copy-ready message (due)</th><th></th></tr>{rows}</table>
<p>Free browser tools: <a href=https://faasss.github.io/faasss/tools/>faasss.github.io/faasss/tools</a> · Templates pack: <a href=https://faasss.gumroad.com/l/ghjuw>Gumroad</a></p>"""
        self.send_response(200); self.send_header("Content-Type","text/html"); self.end_headers(); self.wfile.write(html.encode())
    def do_POST(self):
        n=int(self.headers.get("Content-Length",0)); q=parse_qs(self.rfile.read(n).decode()); leads=load()
        if self.path=="/add":
            leads.append({"name":q["name"][0],"service":q["service"][0],"amount":float(q["amount"][0]),"sent":q["sent"][0] or str(date.today()),"status":"open"})
        elif self.path=="/status":
            leads[int(q["i"][0])]["status"]=q["s"][0]
        save(leads); self.send_response(303); self.send_header("Location","/"); self.end_headers()

if __name__=="__main__":
    HTTPServer(("0.0.0.0",int(os.environ.get("PORT",8000))),H).serve_forever()
