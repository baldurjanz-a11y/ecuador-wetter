#!/usr/bin/env python3
"""Holt El-Niño-Daten, Reisehinweise, Schlagzeilen und eine Wetter-Reserve
und schreibt sie nach docs/data.js. Nur Standardbibliothek, kein API-Key.

Fällt eine Quelle aus, bleibt ihr letzter Stand mit altem Datum erhalten.
"""
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

DOCS = Path(__file__).resolve().parent / "docs"
ZIEL = DOCS / "data.js"
PRAEFIX = "window.DATEN = "

URL_NINO = "https://www.cpc.ncep.noaa.gov/data/indices/rel_wksst9120.txt"
URL_DISKUSSION = ("https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/"
                  "enso_advisory/ensodisc.shtml")
URL_AA = "https://www.auswaertiges-amt.de/opendata/travelwarning/223232"
URL_NEWS = "https://www.primicias.ec/rss/sociedad.xml"
URL_WETTER = "https://api.open-meteo.com/v1/forecast"
URL_GOOGLE = "https://translate.googleapis.com/translate_a/single"
URL_MYMEMORY = "https://api.mymemory.translated.net/get"

WOCHEN = 80          # Länge der Niño-Zeitreihe
NEWS_TAGE = 4        # ältere Schlagzeilen fallen weg
NEWS_MAX = 8
NEWS_AUS = re.compile(r"\bdona", re.I)   # Spendenaufrufe
NEWS_FILTER = re.compile(
    r"inamhi|lluvia|tormenta|inundaci|desborda|desla[vi]|aluvi[oó]n|v[ií]as?\b|"
    r"carretera|alerta|clima\b|pron[oó]stico|\bel ni[ñn]o|fen[oó]meno del ni[ñn]o", re.I)
TAGESWERTE = ("temperature_2m_max,temperature_2m_min,precipitation_sum,"
              "precipitation_hours,precipitation_probability_max,uv_index_max,"
              "shortwave_radiation_sum")


def jetzt():
    return datetime.now(timezone.utc).replace(microsecond=0)


def hole(url, versuche=3):
    """Lädt eine URL als Text. Wiederholt nur bei Fehlern, die vorübergehen können."""
    anfrage = urllib.request.Request(
        url, headers={"User-Agent": "ecuador-wetter/1.0 (privates Reise-Dashboard)"})
    for nr in range(1, versuche + 1):
        try:
            with urllib.request.urlopen(anfrage, timeout=30) as antwort:
                roh = antwort.read()
            break
        except Exception as fehler:
            code = getattr(fehler, "code", None)
            if nr == versuche or (code and code < 500):
                raise
            time.sleep(5 * nr)
    try:
        return roh.decode("utf-8")
    except UnicodeDecodeError:
        return roh.decode("latin-1")


def klartext(markup):
    text = re.sub(r"<[^>]+>", " ", markup)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def datum_en(text):
    """'10 December 2026' -> '2026-12-10', ohne Abhängigkeit von der Locale."""
    monate = ["january", "february", "march", "april", "may", "june", "july",
              "august", "september", "october", "november", "december"]
    tag, monat, jahr = text.split()
    return f"{int(jahr):04d}-{monate.index(monat.lower()) + 1:02d}-{int(tag):02d}"


# ---------- Quellen ----------

def lies_nino_reihe(text):
    kurz = {m: i + 1 for i, m in enumerate(
        "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
    muster = re.compile(r"^\s*(\d{2})([A-Z]{3})(\d{4})((?:\s*-?\d+\.\d+){4})\s*$", re.M)
    reihe = []
    for tag, monat, jahr, werte in muster.findall(text):
        n12, n3, n34, n4 = map(float, re.findall(r"-?\d+\.\d+", werte))
        reihe.append([f"{jahr}-{kurz[monat]:02d}-{tag}", n12, n34])
    if len(reihe) < 10:
        raise ValueError("Niño-Zeitreihe nicht lesbar, Format geändert?")
    return reihe[-WOCHEN:]


def lies_diskussion(markup):
    text = klartext(markup)
    status = re.search(r"ENSO Alert System Status:\s*(.+?)\s*Synopsis", text)
    if not status:
        raise ValueError("NOAA-Warnstufe nicht gefunden, Format geändert?")
    ausgabe = re.search(r"(\d{1,2} [A-Z][a-z]+ \d{4})\s*ENSO Alert System", text)
    naechste = re.search(r"scheduled for\s+(\d{1,2} [A-Z][a-z]+ \d{4})", text)
    # Die Synopsis steht fett; sonst den ersten Satz nehmen.
    fett = re.search(r"Synopsis:?.*?<(strong|b)\b[^>]*>(.*?)</\1>", markup, re.S | re.I)
    synopsis = klartext(fett.group(2)) if fett else ""
    if len(synopsis) < 30:
        satz = re.search(r"Synopsis:?\s*(.{30,400}?\.)(?=\s+[A-Z])", text)
        synopsis = satz.group(1) if satz else ""
    return {
        "status": status.group(1).strip(" :"),
        "ausgabe": datum_en(ausgabe.group(1)) if ausgabe else None,
        "naechste": datum_en(naechste.group(1)) if naechste else None,
        "synopsis": synopsis,
    }


def enso(alt=None):
    return {"reihe": lies_nino_reihe(hole(URL_NINO)), **lies_diskussion(hole(URL_DISKUSSION))}


def lies_aa(text):
    eintrag = json.loads(text)["response"]["223232"]
    zeit = datetime.fromtimestamp(eintrag["lastModified"], timezone.utc)
    aenderung = klartext(re.sub(r"<br\s*/?>", "; ", eintrag.get("lastChanges") or ""))
    aenderung = re.sub(r"^Letzte Änderungen:\s*[; ]*", "", aenderung)
    return {
        "geaendert": zeit.isoformat(),
        "warnung": bool(eintrag.get("warning") or eintrag.get("situationWarning")),
        "teilwarnung": bool(eintrag.get("partialWarning") or eintrag.get("situationPartWarning")),
        "aenderung": re.sub(r"\s*;\s*", "; ", aenderung).strip("; "),
    }


def reisehinweis(alt=None):
    return lies_aa(hole(URL_AA))


def lies_news(text, stand):
    grenze = stand - timedelta(days=NEWS_TAGE)
    treffer = {}
    for item in ET.fromstring(text.encode("utf-8")).iter("item"):
        titel = klartext(item.findtext("title") or "")
        link = (item.findtext("link") or "").strip()
        datum = item.findtext("pubDate")
        if not (titel and datum and link.startswith("https://")):
            continue
        zeit = parsedate_to_datetime(datum).astimezone(timezone.utc)
        if zeit >= grenze and NEWS_FILTER.search(titel) and not NEWS_AUS.search(titel):
            treffer[link] = {"titel": titel, "link": link, "zeit": zeit.isoformat()}
    return sorted(treffer.values(), key=lambda n: n["zeit"], reverse=True)[:NEWS_MAX]


GESPERRT = set()     # Übersetzungsdienste, die in diesem Lauf schon abgelehnt haben


def uebersetze(text):
    """Spanisch -> Englisch mit zwei kostenlosen Diensten ohne Key. None, wenn beide scheitern."""
    if "google" not in GESPERRT:
        try:
            frage = urllib.parse.urlencode({"client": "gtx", "sl": "es", "tl": "en", "dt": "t", "q": text})
            teile = json.loads(hole(f"{URL_GOOGLE}?{frage}", versuche=1))[0]
            ergebnis = "".join(t[0] for t in teile if t and t[0]).strip()
            if ergebnis:
                return ergebnis
        except Exception as fehler:
            print(f"        Übersetzung Google: {type(fehler).__name__}: {fehler}")
            GESPERRT.add("google")
    if "mymemory" not in GESPERRT:
        try:
            frage = urllib.parse.urlencode({"q": text, "langpair": "es|en"})
            antwort = json.loads(hole(f"{URL_MYMEMORY}?{frage}", versuche=1))
            ergebnis = html.unescape(antwort["responseData"]["translatedText"] or "").strip()
            if antwort.get("responseStatus") == 200 and ergebnis and "MYMEMORY WARNING" not in ergebnis.upper():
                return ergebnis
            print(f"        Übersetzung MyMemory: Status {antwort.get('responseStatus')}")
        except Exception as fehler:
            print(f"        Übersetzung MyMemory: {type(fehler).__name__}: {fehler}")
        GESPERRT.add("mymemory")
    return None


def news(alt=None):
    # Fertige Übersetzungen aus dem letzten Lauf wiederverwenden, nur neue Titel übersetzen
    bekannt = {(n["link"], n["titel"]): n["titel_en"] for n in (alt or []) if n.get("titel_en")}
    liste = lies_news(hole(URL_NEWS), jetzt())
    for n in liste:
        n["titel_en"] = bekannt.get((n["link"], n["titel"])) or uebersetze(n["titel"])
    return liste


def orte():
    text = (DOCS / "orte.js").read_text("utf-8")
    return json.loads(text[text.index("= [") + 2:text.rindex("]") + 1])


def wetter(alt=None):
    liste = orte()
    frage = urllib.parse.urlencode({
        "latitude": ",".join(str(o["lat"]) for o in liste),
        "longitude": ",".join(str(o["lon"]) for o in liste),
        "elevation": ",".join(str(o["hoehe"]) for o in liste),
        "daily": TAGESWERTE,
        "current": "temperature_2m,precipitation",
        "timezone": "auto", "past_days": 14, "forecast_days": 16,
    }, safe=",")
    daten = json.loads(hole(f"{URL_WETTER}?{frage}"))
    daten = daten if isinstance(daten, list) else [daten]
    if len(daten) != len(liste):
        raise ValueError("Open-Meteo lieferte nicht alle Orte")
    return {"orte": [o["name"] for o in liste], "antwort": daten}


# ---------- Ablauf ----------

QUELLEN = {"enso": enso, "reisehinweis": reisehinweis, "news": news, "wetter": wetter}


def main():
    try:
        daten = json.loads(ZIEL.read_text("utf-8")[len(PRAEFIX):].rstrip().rstrip(";"))
    except (FileNotFoundError, ValueError):
        daten = {}
    erfolge = 0
    for name, funktion in QUELLEN.items():
        try:
            daten[name] = {"stand": jetzt().isoformat(), "daten": funktion((daten.get(name) or {}).get("daten"))}
            erfolge += 1
            print(f"ok      {name}")
        except Exception as fehler:
            print(f"FEHLER  {name}: {type(fehler).__name__}: {fehler}")
    daten["lauf"] = jetzt().isoformat()
    ZIEL.write_text(PRAEFIX + json.dumps(daten, ensure_ascii=False, indent=1) + ";\n", "utf-8")
    return 0 if erfolge else 1


if __name__ == "__main__":
    sys.exit(main())
