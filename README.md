# Ecuador-Wetter

Eine Seite mit Wetter für Galápagos, Küste, Anden und Amazonas, dazu El-Niño-Stand, Schlagzeilen zu Unwettern und Links zu Straßensperrungen.

## Sofort ansehen

`docs/index.html` doppelklicken. Das Wetter lädt live, El Niño und Schlagzeilen zeigen den Stand aus `docs/data.js`.

## Auf GitHub veröffentlichen

1. Neues öffentliches Repo `ecuador-wetter` anlegen, ohne README.
2. In diesem Ordner:

   ```
   git init -b main
   git add .
   git commit -m "Start"
   git remote add origin https://github.com/DEIN-NAME/ecuador-wetter.git
   git push -u origin main
   ```

3. Im Repo unter **Settings > Pages** als Source **GitHub Actions** wählen.
4. Unter **Actions > Daten aktualisieren** auf **Run workflow** klicken. Der allererste Lauf aus Schritt 2 schlägt fehl, weil Pages da noch nicht eingeschaltet war.

Die Seite liegt dann unter `https://DEIN-NAME.github.io/ecuador-wetter/`.

## Orte ändern

Nur `docs/orte.js` bearbeiten. Seite und Skript lesen beide diese Datei.

## So funktioniert es

| Teil | Quelle | Abruf |
|---|---|---|
| Wetter, Meer | Open-Meteo | live im Browser, höchstens einmal pro Stunde |
| Niño 1+2 und 3.4, Warnstufe | NOAA CPC | GitHub Actions, alle 6 Stunden |
| Reisehinweis | Auswärtiges Amt, Open Data | GitHub Actions |
| Schlagzeilen | Primicias, RSS | GitHub Actions |
| Wetter-Reserve | Open-Meteo | GitHub Actions |

Der Browser holt das Wetter selbst, weil Open-Meteo pro IP-Adresse begrenzt und sich GitHub-Server ihre Adressen teilen. Schlägt die Reserve im Log mit `429` fehl, ist das deshalb kein Problem.

Fällt eine Quelle aus, bleibt ihr letzter Stand mit Datum stehen. Ohne Netz zeigt die Seite das zuletzt geladene Wetter, solange der Browser sie noch öffnen kann.

## Grenzen

- Regenmengen sind Modellwerte, auch für vergangene Tage.
- Inamhi und ECU 911 bieten keine brauchbare Schnittstelle. Die Seite verlinkt sie nur.
- Ändert NOAA sein Textformat, meldet der Lauf `FEHLER enso`, und die Seite zeigt den alten Stand.
