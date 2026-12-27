#!/usr/bin/env python3
"""US03 - Scraper baniola.tn  (Karhbti Price)

Usage:
    pip install requests beautifulsoup4
    python scraper_baniola.py --max-pages 3          # test run (~90 listings)
    python scraper_baniola.py                         # full run (~195 pages)

Output: Web Scraping/Data/baniola_tn_cars.csv when run from Web Scraping/Scripts/
        (same schema as US01, no personal data)
"""
import argparse, csv, logging, random, re, sys, time
from datetime import datetime, timedelta
from pathlib import Path
from urllib import robotparser
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "https://baniola.tn"
LIST_URL = BASE + "/voitures"            # page 1; next pages: /voitures/page/N
UA = "KarhbtiPriceBot/1.0 (academic project, FSEGT Tunis El Manar)"
DELAY = (2.0, 4.0)                        # seconds between requests (random)

FIELDS = ["marque", "modele", "annee", "km", "carburant", "boite", "ville", "cv",
          "finition", "type_vendeur", "type_prix", "prix", "url", "date_annonce_brute",
          "date_collecte", "source"]

log = logging.getLogger("baniola")
session = requests.Session()
session.headers.update({"User-Agent": UA, "Accept-Language": "fr-FR,fr;q=0.9"})


# ---------- robots.txt ----------
def load_robots():
    rp = robotparser.RobotFileParser()
    r = session.get(BASE + "/robots.txt", timeout=20)
    rp.parse(r.text.splitlines() if r.ok else [])
    delay = rp.crawl_delay(UA) or rp.crawl_delay("*")
    return rp, delay


# ---------- HTTP with retries (a network error must not stop the run) ----------
last_status = None   # 200 / 404 / "error"


def get(url, rp, retries=3):
    global last_status
    if not rp.can_fetch(UA, url):
        log.warning("Blocked by robots.txt: %s", url)
        return None
    for i in range(1, retries + 1):
        try:
            r = session.get(url, timeout=25)
            if r.status_code == 200:
                last_status = 200
                return r.text
            if r.status_code in (404, 410):
                last_status = 404
                return None
            log.warning("HTTP %s on %s (try %d)", r.status_code, url, i)
        except requests.RequestException as e:
            log.warning("Network error %s (try %d): %s", url, i, e)
        time.sleep(5 * i)
    last_status = "error"
    return None


# ---------- parsing ----------
def lines_of(soup):
    return [l.strip() for l in soup.get_text("\n").split("\n") if l.strip()]


def after_label(lines, label):
    """Value on the line following a label such as 'Marque'."""
    for i, l in enumerate(lines[:-1]):
        if l.lower().rstrip(":") == label.lower():
            return lines[i + 1]
    return ""


def to_int(s):
    d = re.sub(r"[^\d]", "", s or "")
    return int(d) if d else ""


def relative_to_date(txt, now):
    m = re.search(r"il y a (\d+)\s*(minute|heure|jour|semaine|mois|an)", txt or "", re.I)
    if not m:
        return ""
    n, unit = int(m.group(1)), m.group(2).lower()
    days = {"minute": 0, "heure": 0, "jour": n, "semaine": 7 * n, "mois": 30 * n, "an": 365 * n}[unit]
    return (now - timedelta(days=days)).strftime("%Y-%m-%d")


def parse_listing(html, url, now):
    soup = BeautifulSoup(html, "html.parser")
    # Remove seller/contact blocks BEFORE reading text (privacy: no name/phone)
    for t in soup(["script", "style", "noscript", "header", "footer", "nav"]):
        t.decompose()
    lines = lines_of(soup)
    text = "\n".join(lines)

    title = (soup.find("h1").get_text(" ", strip=True) if soup.find("h1") else "")
    # Header zone = everything before the "Caractéristiques" block (avoids prices of similar ads)
    cut = next((j for j, l in enumerate(lines) if l.lower().startswith("caractéristiques")), len(lines))
    head = lines[:cut]
    head_text = "\n".join(head)
    no_price = bool(re.search(r"prix non spécifié|prix sur demande", head_text, re.I))
    price_m = None if no_price else re.search(r"(\d[\d\s\u202f\u00a0]*)\s*(?:DT|TND)", head_text)
    km = after_label(lines, "Kilométrage")
    boite = after_label(lines, "Boîte de vitesse")
    modele = after_label(lines, "Modèle")

    seller = ""
    for k in ("Showroom", "Professionnel", "Concessionnaire", "Agence", "Particulier"):
        if re.search(rf"\b{k}\b", text):
            seller = k
            break

    cv_m = re.search(r"\b(\d{1,2})\s*(?:cv|CV)\b", text)
    cv = int(cv_m.group(1)) if cv_m and 3 <= int(cv_m.group(1)) <= 20 else ""
    dm = re.search(r"Il y a [^\n]+", text)
    date_raw = dm.group(0) if dm else ""
    ville = ""
    m_city = re.search(r"^([A-ZÉ][\w'’\- ]+),\s*[A-ZÉ][\w'’\- ]+$", text, re.M)
    if m_city:
        ville = m_city.group(1)

    # "Négociable" only counts if it sits right next to the price line
    type_prix = "Non spécifié" if no_price else "Fixe"
    for i, l in enumerate(head):
        if re.match(r"\d[\d\s\u202f\u00a0]*\s*(?:DT|TND)", l):
            if any("négociable" in x.lower() for x in head[max(0, i - 1):i + 2]):
                type_prix = "Négociable"
            break

    return {
        "marque": after_label(lines, "Marque"),
        "modele": modele,
        "annee": to_int(after_label(lines, "Année")),
        "km": to_int(km),
        "carburant": after_label(lines, "Carburant"),
        "boite": boite,
        "ville": ville,
        "cv": cv,
        "finition": modele,            # baniola mixes model + trim ("Ibiza FR"); split in US06
        "type_vendeur": seller,
        "type_prix": type_prix,
        "prix": to_int(price_m.group(1)) if price_m else "",
        "url": url,
        "date_annonce_brute": date_raw,
        "date_collecte": now.strftime("%Y-%m-%d"),
        "source": "baniola.tn",
        "_title": title,
    }


def listing_cards(html):
    """{url: True/False}: is the word 'Négociable' shown on THIS ad's card in the list page."""
    soup = BeautifulSoup(html, "html.parser")
    pat = re.compile(r"/details/(\d+)/")
    out = {}
    for a in soup.find_all("a", href=pat):
        url = urljoin(BASE, a["href"].split("#")[0])
        ad_id = pat.search(a["href"]).group(1)
        node = a
        # climb until the parent would contain another ad's link -> node = this ad's card
        while node.parent is not None and node.parent.name not in ("body", "html"):
            ids = {pat.search(x["href"]).group(1) for x in node.parent.find_all("a", href=pat)}
            if ids - {ad_id}:
                break
            node = node.parent
        out[url] = out.get(url, False) or bool(re.search(r"négociable", node.get_text(" "), re.I))
    return out


# ---------- main ----------
def default_out():
    """In the team repo (Web Scraping/Scripts/<this file>) -> Web Scraping/Data/baniola_tn_cars.csv"""
    here = Path(__file__).resolve().parent
    if here.name.lower() == "scripts":
        return str(here.parent / "Data" / "baniola_tn_cars.csv")
    return "data/raw/baniola_tn_cars.csv"



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-pages", type=int, default=200)
    ap.add_argument("--out", default=default_out())
    ap.add_argument("--sorts", default=",recent,prix_asc,prix_desc",
                    help="comma list; each sort order reaches different ads ('' = default)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    rp, rdelay = load_robots()
    delay = (max(DELAY[0], rdelay or 0), max(DELAY[1], (rdelay or 0) + 1))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)

    seen = set()
    if Path(args.out).exists():              # resume after interruption
        with open(args.out, encoding="utf-8") as f:
            seen = {r["url"] for r in csv.DictReader(f)}
    new_file = not Path(args.out).exists()
    now = datetime.now()

    with open(args.out, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        if new_file:
            w.writeheader()
        for sort in args.sorts.split(","):
            q = f"?sort={sort}" if sort else ""
            fails = 0
            log.info("=== Sort order: %s ===", sort or "default")
            for page in range(1, args.max_pages + 1):
                url = (LIST_URL if page == 1 else f"{LIST_URL}/page/{page}") + q
                html = get(url, rp)
                time.sleep(random.uniform(*delay))
                if html is None:
                    if last_status == 404:
                        log.info("Page %d not found -> end of this sort", page)
                        break
                    fails += 1                     # server error: skip page, keep going
                    log.warning("Skipping page %d (error #%d in a row)", page, fails)
                    if fails >= 5:
                        log.warning("5 errors in a row -> next sort order")
                        break
                    continue
                fails = 0
                cards = listing_cards(html)
                if not cards:
                    log.info("No listings on page %d -> end of this sort", page)
                    break
                for u in cards:
                    if u in seen:
                        continue
                    page_html = get(u, rp)
                    time.sleep(random.uniform(*delay))
                    if not page_html:
                        continue
                    try:
                        row = parse_listing(page_html, u, now)
                        if row["type_prix"] != "Non spécifié":   # card is the reliable source
                            row["type_prix"] = "Négociable" if cards.get(u) else "Fixe"
                        w.writerow(row)
                        f.flush()
                        seen.add(u)
                    except Exception as e:      # one bad page never stops the run
                        log.error("Parse error %s: %s", u, e)
                log.info("Page %d done - %d listings total", page, len(seen))
    log.info("Finished: %s (%d rows)", args.out, len(seen))


if __name__ == "__main__":
    sys.exit(main())
