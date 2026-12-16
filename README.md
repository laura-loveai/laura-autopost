# Laura Autopost

Postet Bilder automatisch auf @laura_loveai und @laura.velvet.xo (früher @laura.love.ai) (jedes Konto mit eigenem Plan). GitHub prüft stündlich, was fällig ist.
Es wird nur gepostet, was in `posts.json` auf `"freigegeben": true` steht.

## Einmal einrichten

1. Auf github.com ein **öffentliches** Repository anlegen und alle Dateien hochladen,
   auch den Ordner `.github`. Er ist auf dem Mac versteckt: Cmd + Shift + Punkt zeigt ihn.
2. Auf developers.facebook.com eine App anlegen, "Instagram API with Instagram Login"
   hinzufügen und @laura_loveai verbinden.
   Rechte: `instagram_business_basic` und `instagram_business_content_publish`.
3. Im App-Dashboard einen Zugangsschlüssel (Token) erzeugen.
4. Im Repository: Settings > Secrets and variables > Actions > New repository secret.
   Name: `IG_TOKEN`, Wert: der Schlüssel. Niemals in eine Datei oder einen Chat schreiben.
5. Actions > Instagram-Posts > Run workflow. "Nur testen" angehakt lassen.
   Im Protokoll muss "Verbunden mit @laura_loveai" stehen.

## Storys

Storys: Eintrag mit `"story": true`, Bild 9:16 (1080x1920) in `bilder/storys`, Caption leer. Link-Sticker kann die API nicht setzen, deshalb steht „More of me · link in bio“ im Bild.

## Jede Woche

1. Bilder als **JPG** in den Ordner `bilder` laden (Hochformat 4:5).
2. In `posts.json` Datum, Bildname und Caption eintragen. Jede `id` nur einmal verwenden.
3. `"freigegeben": true` setzen (ohne Anführungszeichen um true).

## Wichtig

- Das Repository ist öffentlich: nur jugendfreie Bilder hochladen, die du auch posten willst.
- Den Schlüssel etwa alle 50 Tage neu erzeugen und `IG_TOKEN` ersetzen. Er läuft nach 60 Tagen ab.
- Posts können bis zu etwa einer Stunde später kommen, manchmal noch etwas mehr.
- Ist ein Post über 24 Stunden zu spät, wird er übersprungen.
- KI-Kennzeichnung: steht in Bio und Hashtags. Die KI-Markierung von Instagram setzt dieses
  Programm nicht. Bitte in der App prüfen.
- Zweites Konto @laura.velvet.xo (früher @laura.love.ai, Dateinamen bleiben): eigener Plan in `posts-laura.love.ai.json` (gleicher Aufbau wie `posts.json`), Bilder in `bilder/laura.love.ai/`,
  Schlüssel als Secret `LAURANEW`, Status in `posted-laura.love.ai.json`. Nie dieselben Bilder oder Texte wie bei @laura_loveai verwenden.
- Anhalten: Actions > Instagram-Posts > ... > Disable workflow.

## X (Twitter)

Plan in `posts-x.json` (Felder: id, datum, text, bild oder bilder (max. 4), freigegeben), Bilder in `bilder/x/`. Anmeldung per OAuth 2.0 mit PKCE: Secrets `X_CLIENT_ID`, `X_CLIENT_SECRET`, Rücksprung-Adresse https://github.com/laura-loveai/laura-autopost. Der Refresh-Token liegt nur verschlüsselt in `x_token.enc` und wird bei jedem Lauf erneuert. Workflow „X-Posts“, Status in `posted-x.json`. Posts werden als KI-Inhalt (made_with_ai) gekennzeichnet; „Medien als sensibel kennzeichnen“ im X-Profil einschalten.
