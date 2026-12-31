"""Postet freigegebene, fällige Bilder aus dem Postingplan des Kontos über die offizielle Instagram-API."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

FB_TOKEN = os.getenv("IG_TOKEN", "").strip().startswith("EAA")  # Facebook-Login-Token statt Instagram-Login
API = ("https://graph.facebook.com/" if FB_TOKEN else "https://graph.instagram.com/") + os.getenv("IG_API_VERSION", "v26.0")
IG_ID = os.getenv("IG_USER_ID", "")
ACCOUNT = os.getenv("IG_ACCOUNT", "laura_loveai")
DELAY = timedelta(minutes=int(os.getenv("DELAY_MIN", "0")))
TZ = ZoneInfo("Europe/Berlin")
MAX_LATE = timedelta(hours=24)
STATE = Path(os.getenv("STATE_FILE", "posted.json"))
PLAN = Path(os.getenv("POSTS_FILE", "posts.json"))


def call(method, path, **params):
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET" and data:
        url += "?" + data.decode()
    req = urllib.request.Request(url, data=data if method == "POST" else None, method=method,
                                 headers={"Authorization": "Bearer " + os.environ["IG_TOKEN"].strip()})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Instagram meldet {e.code}: {e.read().decode()[:400]}")


def due_posts(posts, done, now):
    for p in posts:
        when = datetime.strptime(p["datum"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ) + DELAY
        if p["id"] in done or p.get("freigegeben") is not True or when > now:
            continue
        if now - when > MAX_LATE:
            print(f"{p['id']}: über 24 Stunden zu spät, übersprungen. Bitte Datum ändern.")
            continue
        yield p


def media_of(p):
    """Dateien eines Posts: "video" (Reel), "bilder" (Karussell) oder "bild" (auch Story mit "story": true)."""
    return [p["video"]] if "video" in p else p.get("bilder") or [p["bild"]]


def check_files(p):
    files = media_of(p)
    endings = (".mp4",) if "video" in p else (".jpg", ".jpeg")
    if len(files) > 10:
        raise RuntimeError("Höchstens 10 Bilder pro Karussell")
    for f in files:
        if not f.lower().endswith(endings) or not Path(f).is_file():
            raise RuntimeError(f"Datei fehlt oder falsches Format: {f}")


def wait_ready(box):
    status = None
    for _ in range(20):
        status = call("GET", box, fields="status_code")["status_code"]
        if status == "FINISHED":
            return
        if status != "IN_PROGRESS":
            break
        time.sleep(15)
    raise RuntimeError(f"Datei wurde nicht verarbeitet (Status {status})")


def publish(p, user_id):
    base = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{os.environ['GITHUB_SHA']}/"
    urls = [base + urllib.parse.quote(f) for f in media_of(p)]
    if p.get("story"):
        if "video" in p:
            box = call("POST", f"{user_id}/media", media_type="STORIES", video_url=urls[0])["id"]
        else:
            box = call("POST", f"{user_id}/media", media_type="STORIES", image_url=urls[0])["id"]
    elif "video" in p:
        box = call("POST", f"{user_id}/media", media_type="REELS", video_url=urls[0],
                   share_to_feed="true", caption=p["caption"])["id"]
    elif len(urls) > 1:
        children = [call("POST", f"{user_id}/media", image_url=u, is_carousel_item="true")["id"] for u in urls]
        for c in children:
            wait_ready(c)
        box = call("POST", f"{user_id}/media", media_type="CAROUSEL", children=",".join(children),
                   caption=p["caption"])["id"]
    else:
        box = call("POST", f"{user_id}/media", image_url=urls[0], caption=p["caption"])["id"]
    wait_ready(box)
    return call("POST", f"{user_id}/media_publish", creation_id=box)["id"]


def main():
    if not os.getenv("IG_TOKEN"):
        print(f"Kein Schlüssel für @{ACCOUNT} hinterlegt, übersprungen.")
        return 0
    dry = os.getenv("DRY_RUN") == "true"
    posts = json.loads(PLAN.read_text(encoding="utf-8"))
    done = json.loads(STATE.read_text()) if STATE.exists() else {}
    due = list(due_posts(posts, done, datetime.now(TZ)))
    if not due and not dry:
        print("Nichts fällig.")
        return 0
    if FB_TOKEN:
        if not IG_ID:
            raise RuntimeError("Facebook-Token (EAA…) braucht IG_USER_ID im Workflow")
        me = call("GET", IG_ID, fields="id,username")
        me["user_id"] = me["id"]
    else:
        me = call("GET", "me", fields="user_id,username")
    if me["username"] != ACCOUNT:
        raise RuntimeError(f"Falsches Konto: {me['username']}")
    print(f"Verbunden mit @{ACCOUNT}. Fällig: {len(due)}")
    if not due:
        return 0
    recent = {m.get("caption", "").strip(): m["id"]
              for m in call("GET", f"{me['user_id']}/media", fields="id,caption", limit=25).get("data", [])}
    errors = 0
    for p in due:
        try:
            check_files(p)
            if dry:
                print(f"TEST {p['id']}: würde jetzt gepostet.")
                continue
            # Schutz vor Doppelposts, falls ein früherer Lauf nach dem Posten abbrach
            dup = None if p.get("story") else recent.get(p["caption"].strip())
            done[p["id"]] = dup or publish(p, me["user_id"])
            STATE.write_text(json.dumps(done, indent=2))
            print(f"{p['id']}: gepostet.")
        except Exception as e:
            errors += 1
            print(f"{p['id']}: FEHLER {e}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
