"""python generate.py make SITE_DIR | python generate.py post SITE_DIR
make: kay-sayeb video jdid f SITE_DIR w kay-zidou f index.json. post: ghir f mode automatique."""
import base64, json, os, random, sys, tempfile
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests
import buffer_api, engine

PROJECT = "casa-videos"; TZ = ZoneInfo("Africa/Casablanca"); KEEP = 14
FS = f"https://firestore.googleapis.com/v1/projects/{PROJECT}/databases/(default)/documents"
DEFAULTS = {"p1": 275, "p2": 450, "p3": 600, "handle": "@casa_shoees_", "hashtags": "#casashoes #sneakers #maroc", "auto": False, "postTime": "19:00"}

def val(v):
    k, x = next(iter(v.items())); return int(x) if k == "integerValue" else x

def fields(d): return {k: val(v) for k, v in d.get("fields", {}).items()}

def settings():
    r = requests.get(f"{FS}/settings/main", timeout=30)
    if r.status_code == 404: return dict(DEFAULTS)
    r.raise_for_status(); return {**DEFAULTS, **fields(r.json())}

def media(td):
    products, reviews = engine.builtin(); token = ""; n = 0
    while n < 40:
        r = requests.get(f"{FS}/media", params={"pageSize": 10, "pageToken": token}, timeout=60); r.raise_for_status(); j = r.json()
        for d in j.get("documents", []):
            m = fields(d); p = os.path.join(td, f"{n}.jpg"); n += 1
            try:
                with open(p, "wb") as f: f.write(base64.b64decode(m["data"]))
                engine.load(p)
            except Exception as ex: print("tswira ma khdematch:", ex); continue
            (reviews if m.get("kind") == "review" else products).insert(0, {"path": p, "label": m.get("label", "")})
        token = j.get("nextPageToken", "")
        if not token: break
    return products, reviews

def due_at(hhmm, now=None):
    now = now or datetime.now(TZ)
    try: h, m = map(int, str(hhmm).split(":")); d = now.replace(hour=h, minute=m, second=0, microsecond=0)
    except ValueError: return None
    return None if d < now + timedelta(minutes=5) else d.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%S.000Z")

def make(site):
    os.makedirs(f"{site}/videos", exist_ok=True); idx = f"{site}/index.json"
    items = json.load(open(idx, encoding="utf-8")) if os.path.exists(idx) else []
    now = datetime.now(TZ); day = now.strftime("%Y-%m-%d"); scheduled = os.environ.get("GITHUB_EVENT_NAME") == "schedule"
    if scheduled and any(x["id"].startswith(day) for x in items): print("video dyal lyoum déjà kayn"); return
    cfg = settings(); seed = random.randrange(10**6); vid = now.strftime("%Y-%m-%d-%H%M%S")
    last = engine.TEMPLATES.index(items[0]["template"]) if items and items[0]["template"] in engine.TEMPLATES else -1
    with tempfile.TemporaryDirectory() as td:
        pr, rv = media(td)
        name, sc, cap, title = engine.build(engine.TEMPLATES[(last + 1) % 4], seed, pr, rv, cfg)
        engine.render(sc, seed, f"{site}/videos/{vid}.mp4")
    items.insert(0, {"id": vid, "template": name, "caption": cap, "title": title, "url": f"{os.environ['SITE_URL'].rstrip('/')}/videos/{vid}.mp4",
                     "auto": bool(cfg["auto"] and scheduled)})
    for x in items[KEEP:]:
        p = f"{site}/videos/{x['id']}.mp4"
        if os.path.exists(p): os.remove(p)
    json.dump(items[:KEEP], open(idx, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.write(f"new=true\nauto={str(items[0]['auto']).lower()}\n")
    print(vid, name)

def post(site):
    x = json.load(open(f"{site}/index.json", encoding="utf-8"))[0]; key = os.environ.get("BUFFER_API_KEY", ""); bad = []
    if not key: sys.exit("Khassek tzid BUFFER_API_KEY f GitHub Secrets")
    chans = buffer_api.channels(key)
    if not chans: sys.exit("Ma l9it 7ta compte f Buffer")
    due = due_at(settings()["postTime"])
    for s, c in chans.items():
        try: print(s, buffer_api.create(key, buffer_api.payload(s, c, x["url"], x["caption"], x["title"], due)))
        except Exception as ex: bad.append(f"{s}: {ex}")
    if bad: sys.exit("\n".join(bad))

if __name__ == "__main__": {"make": make, "post": post}[sys.argv[1]](sys.argv[2])
