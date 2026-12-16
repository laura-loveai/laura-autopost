"""Postet freigegebene, fällige Beiträge aus posts-x.json auf X (OAuth 2.0 mit PKCE).

Der Refresh-Token liegt nur verschlüsselt in x_token.enc (Schlüssel aus X_CLIENT_SECRET abgeleitet)
und wird bei jedem Lauf erneuert. Erstanmeldung: Workflow „X-Posts“ mit den Eingaben code und verifier.
"""
import base64, hashlib, json, os, sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import requests
from cryptography.fernet import Fernet

TZ = ZoneInfo("Europe/Berlin")
MAX_LATE = timedelta(hours=24)
PLAN, STATE, TOKEN = Path("posts-x.json"), Path("posted-x.json"), Path("x_token.enc")
API = "https://api.x.com/2"
REDIRECT = "https://github.com/laura-loveai/laura-autopost"
CID, CSEC = os.getenv("X_CLIENT_ID", "").strip(), os.getenv("X_CLIENT_SECRET", "").strip()


def fernet():
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(("laura-x:" + CSEC).encode()).digest()))


def token_call(data):
    r = requests.post(f"{API}/oauth2/token", data=data, auth=(CID, CSEC), timeout=30)
    if r.status_code >= 300:
        raise RuntimeError(f"Token: X meldet {r.status_code}: {r.text[:300]}")
    t = r.json()
    if "refresh_token" not in t:
        raise RuntimeError("Kein Refresh-Token erhalten (Scope offline.access fehlt?)")
    TOKEN.write_bytes(fernet().encrypt(t["refresh_token"].encode()))
    return t["access_token"]


def access_token():
    print(f"Prüfwerte: Client-ID {hashlib.sha256(CID.encode()).hexdigest()[:8]}, Secret-Länge {len(CSEC)}")
    code = os.getenv("X_CODE", "").strip()
    if code:
        if "code=" in code:  # ganze Rücksprung-Adresse eingefügt
            code = code.split("code=")[1].split("&")[0]
        print("Erstanmeldung: tausche Code gegen Token.")
        return token_call({"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT,
                           "code_verifier": os.environ["X_VERIFIER"].strip(), "client_id": CID})
    if not TOKEN.exists():
        raise RuntimeError("Noch keine Anmeldung bei X (x_token.enc fehlt).")
    refresh = fernet().decrypt(TOKEN.read_bytes()).decode()
    return token_call({"grant_type": "refresh_token", "refresh_token": refresh, "client_id": CID})


def check(r, what):
    if r.status_code >= 300:
        raise RuntimeError(f"{what}: X meldet {r.status_code}: {r.text[:400]}")
    return r.json()


def main():
    if not (CID and CSEC):
        print("Keine X-Schlüssel hinterlegt, übersprungen.")
        return 0
    plan = json.loads(PLAN.read_text(encoding="utf-8")) if PLAN.exists() else []
    done = json.loads(STATE.read_text()) if STATE.exists() else {}
    now, dry = datetime.now(TZ), os.getenv("DRY_RUN") == "true"
    due = [p for p in plan if p["id"] not in done and p.get("freigegeben") is True
           and datetime.strptime(p["datum"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ) <= now]
    if not due and not dry and not os.getenv("X_CODE"):
        print("Nichts fällig.")
        return 0
    h = {"Authorization": "Bearer " + access_token()}
    me = check(requests.get(f"{API}/users/me", headers=h, timeout=30), "Anmeldung")["data"]
    print(f"Verbunden mit X @{me['username']}. Fällig: {len(due)}")
    errors = 0
    for p in due:
        when = datetime.strptime(p["datum"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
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
                    r = check(requests.post(f"{API}/media/upload", headers=h, files={"media": f},
                                            data={"media_category": "tweet_image"}, timeout=120), "Bild-Upload")
                ids.append(r["data"]["id"])
            body = {"text": p["text"], "made_with_ai": True}
            if ids:
                body["media"] = {"media_ids": ids}
            r = check(requests.post(f"{API}/tweets", headers=h, json=body, timeout=30), "Post")
            done[p["id"]] = r["data"]["id"]
            STATE.write_text(json.dumps(done, indent=2))
            print(f"{p['id']}: gepostet.")
        except Exception as e:
            errors += 1
            print(f"{p['id']}: FEHLER {e}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
