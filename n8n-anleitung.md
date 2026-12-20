# Anleitung für n8n: Instagram-Posting für Laura

## Ziel
n8n veröffentlicht die geplanten Instagram-Beiträge, Storys und Reels für zwei Konten. Was wann gepostet wird, steht in Plan-Dateien im GitHub-Repository **laura-loveai/laura-autopost** (öffentlich, Zweig `main`). Die Plan-Dateien und Bilder erstellt Claude weiterhin. n8n übernimmt nur das Veröffentlichen.

## Konten und Dateien

| Instagram-Konto | Plan-Datei | Status-Datei | Schlüssel (in n8n als Credential hinterlegen) |
|---|---|---|---|
| @laura_loveai | `posts.json` | `posted.json` | Instagram-Token von @laura_loveai (GitHub-Secret `IG_TOKEN`) |
| @laura.velvet.xo | `posts-laura.love.ai.json` | `posted-laura.love.ai.json` | Instagram-Token von @laura.velvet.xo (GitHub-Secret `LAURANEW`) |

Die Tokens trägt die Betreiberin selbst in n8n ein. Sie gehören nie in einen Chat oder in einen Workflow als Klartext.

## Aufbau eines Plan-Eintrags
Jede Plan-Datei ist eine JSON-Liste mit Einträgen wie diesem:
```json
{"id": "post-24-12", "datum": "2026-12-24 18:30", "bild": "bilder/laura.love.ai/post-24-12.jpg",
 "caption": "…", "freigegeben": true}
```
- `datum`: Uhrzeit in deutscher Zeit (Europe/Berlin), Format `JJJJ-MM-TT HH:MM`.
- **Art des Eintrags:**
  - `"story": true` mit `"bild"` → Bild-Story
  - `"story": true` mit `"video"` → Video-Story (Sprech-Story)
  - `"video"` ohne `story` → Reel (mit Caption, auch im Feed anzeigen)
  - `"bilder": [...]` (2–10 Bilder) → Karussell
  - `"bild"` → einzelner Feed-Beitrag
- **Datei-Link für Instagram:** `https://raw.githubusercontent.com/laura-loveai/laura-autopost/main/` + Dateipfad. Leerzeichen und Sonderzeichen im Pfad URL-kodieren.

## Ablauf (alle 15 Minuten, je Konto)
1. Plan-Datei und Status-Datei von GitHub lesen, entweder per GitHub-API oder über die raw-Links.
2. **Fällig** ist ein Eintrag, wenn alle diese Bedingungen erfüllt sind:
   - `freigegeben` ist `true`,
   - seine `id` steht noch nicht in der Status-Datei,
   - `datum` liegt in der Vergangenheit,
   - `datum` ist höchstens 24 Stunden her. Ältere Einträge überspringen und der Betreiberin melden.
3. Prüfen, dass das Token zum richtigen Konto gehört: `GET https://graph.instagram.com/v26.0/me?fields=user_id,username`. Der `username` muss genau zum Konto passen, sonst abbrechen.
4. **Schutz vor Doppelposts** (nicht bei Storys):
   - Die letzten 25 Beiträge holen: `GET /me/media?fields=id,caption&limit=25`.
   - Gibt es schon einen Beitrag mit genau derselben Caption, nicht neu posten. Stattdessen dessen `id` als „gepostet“ eintragen.
5. **Container anlegen:** `POST https://graph.instagram.com/v26.0/{user_id}/media`
   - Bild-Story: `media_type=STORIES`, `image_url=<Link>`
   - Video-Story: `media_type=STORIES`, `video_url=<Link>`
   - Reel: `media_type=REELS`, `video_url=<Link>`, `share_to_feed=true`, `caption=<caption>`
   - Einzelbild: `image_url=<Link>`, `caption=<caption>`
   - Karussell:
     1. Je Bild einen Container mit `image_url=<Link>` und `is_carousel_item=true` anlegen.
     2. Warten, bis jeder fertig ist (siehe Schritt 6).
     3. Dann `media_type=CAROUSEL`, `children=<IDs mit Komma>`, `caption=<caption>` senden.
6. **Warten, bis der Container fertig ist:**
   - Alle 15 Sekunden `GET /{container_id}?fields=status_code` abfragen, höchstens 20 Mal.
   - Erst bei `FINISHED` weitermachen. Bei `ERROR` abbrechen und der Betreiberin melden.
7. **Veröffentlichen:** `POST /{user_id}/media_publish` mit `creation_id=<container_id>`. Die Antwort enthält die Beitrags-ID.
8. **Status speichern:**
   - In die Status-Datei `"<id>": "<Beitrags-ID>"` eintragen.
   - Die Datei per GitHub-API zurück ins Repository schreiben: `PUT /repos/laura-loveai/laura-autopost/contents/<Status-Datei>`, mit dem aktuellen `sha` der Datei und einem Base64-kodierten Inhalt.
   - Dafür braucht n8n ein GitHub-Token mit Schreibrecht auf dieses Repository.
   - Die Status-Datei ist wichtig: Ohne sie würde der Beitrag doppelt gepostet, und Claude sieht daran, was schon online ist.
9. Einträge nacheinander abarbeiten, nicht gleichzeitig. Ein Fehler bei einem Eintrag darf die anderen nicht stoppen. Bei Fehlern die Betreiberin benachrichtigen, mit der Fehlermeldung von Instagram.

## Wichtig beim Umstieg
- **Nicht doppelt posten:** Im Repository läuft noch der GitHub-Workflow „Instagram-Posts“ (`.github/workflows/post.yml`), der dieselben Plan-Dateien postet.
  - Sobald n8n erfolgreich getestet ist, muss dieser Workflow deaktiviert werden: GitHub → Actions → „Instagram-Posts“ → „…“ → „Disable workflow“. Die Betreiberin oder Claude kann das machen.
  - Bis dahin n8n nur im Testmodus laufen lassen: alles prüfen, aber nicht veröffentlichen.
- Beide Systeme schreiben in dieselben Status-Dateien. Ein Eintrag, der dort steht, wird von keinem der beiden noch einmal gepostet.
- Der X-Workflow („X-Posts“, `x.yml`) bleibt unverändert bei GitHub.
- Die Plan-Dateien nicht verändern, nur lesen. Neue Einträge legt Claude an.
- Die Instagram-Tokens laufen nach etwa 60 Tagen ab (erstellt Mitte Dezember 2026). Spätestens Anfang Februar 2027 müssen sie erneuert werden, sonst meldet Instagram den Fehler 190.
