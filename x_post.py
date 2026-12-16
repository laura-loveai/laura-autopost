"""Postet freigegebene, fällige Beiträge aus posts-x.json auf X (Bild + Text), als KI-Inhalt gekennzeichnet."""
import json, os, sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from requests_oauthlib import OAuth1Session

TZ = ZoneInfo("Europe/Berlin")
MAX_LATE = timedelta(hours=24)
PLAN, STATE = Path("posts-x.json"), Path("posted-x.json")
API = "https://api.x.com/2"


def session():
    return OAuth1Session(os.environ["X_API_KEY"], os.environ["X_API_SECRET"],
                         os.environ["X_ACCESS_TOKEN"], os.environ["X_ACCESS_SECRET"])


def check(r, what):
    if r.status_code >= 300:
        raise RuntimeError(f"{what}: X meldet {r.status_code}: {r.text[:400]}")
    return r.json()


def main():
    if not os.getenv("X_API_KEY"):
        print("Keine X-Schlüssel hinterlegt, übersprungen.")
        return 0
    dry = os.getenv("DRY_RUN") == "true"
    x = session()
    me = check(x.get(f"{API}/users/me"), "Anmeldung")["data"]
    print(f"Verbunden mit X @{me['username']}.")
    plan = json.loads(PLAN.read_text(encoding="utf-8")) if PLAN.exists() else []
    done = json.loads(STATE.read_text()) if STATE.exists() else {}
    now, errors = datetime.now(TZ), 0
    for p in plan:
        when = datetime.strptime(p["datum"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
        if p["id"] in done or p.get("freigegeben") is not True or when > now:
            continue
        if now - when > MAX_LATE:
            print(f"{p['id']}: über 24 Stunden zu spät, übersprungen.")
            continue
        try:
            bilder = p.get("bilder") or ([p["bild"]] if p.get("bild") else [])
            for b in bilder:
                if not Path(b).is_file():
                    raise RuntimeError(f"Bild fehlt: {b}")
            if dry:
                print(f"TEST {p['id']}: würde jetzt gepostet.")
                continue
            ids = []
            for b in bilder[:4]:
                with open(b, "rb") as f:
                    r = check(x.post(f"{API}/media/upload", files={"media": f},
                                     data={"media_category": "tweet_image"}), "Bild-Upload")
                ids.append(r["data"]["id"])
            body = {"text": p["text"], "made_with_ai": True}
            if ids:
                body["media"] = {"media_ids": ids}
            r = check(x.post(f"{API}/tweets", json=body), "Post")
            done[p["id"]] = r["data"]["id"]
            STATE.write_text(json.dumps(done, indent=2))
            print(f"{p['id']}: gepostet.")
        except Exception as e:
            errors += 1
            print(f"{p['id']}: FEHLER {e}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
