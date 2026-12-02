import argparse, csv, json, logging, random, re, time, unicodedata
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

BASE = "https://www.tayara.tn"
LIST_URL = BASE + "/ads/c/v%C3%A9hicules/voitures/?page={}"
USER_AGENT = "TayaraStudyScraper/1.0"
FIELDS = ["id", "marque", "modele", "annee", "kilometrage", "carburant",
          "boite", "ville", "puissance_fiscale", "finition", "type_vendeur",
          "type_prix", "prix"]
AD_RE = re.compile(r"/item/voitures/([^/]+)/(?:[^/]+/)*([0-9a-f]{24})/?$")
VILLES = {"gabs": "Gabès", "bja": "Béja", "mdenine": "Médenine", "kbili": "Kébili"}
log = logging.getLogger("tayara")

# Même dossier de sortie que le scraper automobile.tn : <dossier parent du script>/Data
DATA_DIR = Path(__file__).resolve().parents[1] / "Data"
DEFAULT_OUT = DATA_DIR / "tayara_tn_cars.csv"


class RobotsDisallowed(Exception):
    pass


def norm(text):
    text = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in text if not unicodedata.combining(c)).lower().strip(" :")


def safe(url):
    """URL sans le titre de l'annonce, pour les journaux."""
    return re.sub(r"(/item/).*/([0-9a-f]{24})/?$", r"\1\2", url)


def encode(url):
    p = urlsplit(url)
    return urlunsplit((p.scheme, p.netloc, quote(p.path, safe="/%,"), p.query, ""))


class TayaraSession(requests.Session):
    """Accepte les redirections dont l'adresse est en Latin-1 (ex. « é » brut)."""

    def get_redirect_target(self, resp):
        try:
            target = super().get_redirect_target(resp)
        except UnicodeDecodeError:
            target = quote(resp.headers["location"], safe=":/?&=%,#+")
        if target:
            log.info("Redirection %d vers %s", resp.status_code, safe(target))
        return target


class Client:
    """HTTP poli : robots.txt, délai entre requêtes, reprises sur erreur."""

    def __init__(self, delay=3.0, retries=3, timeout=20, session=None, sleep=time.sleep):
        self.delay, self.retries, self.timeout, self.sleep = delay, retries, timeout, sleep
        self.session = session or TayaraSession()
        self.session.headers["User-Agent"] = USER_AGENT
        self.robots = None

    def _request(self, url):
        """Retourne la réponse, ou None si toutes les tentatives échouent."""
        for attempt in range(1, self.retries + 1):
            self.sleep(self.delay * attempt + random.uniform(0, 1))
            try:
                r = self.session.get(url, timeout=self.timeout)
            except requests.RequestException as e:
                log.warning("Erreur réseau (%d/%d) %s : %s", attempt, self.retries, safe(url), type(e).__name__)
                continue
            if r.status_code == 429 or r.status_code >= 500:
                log.warning("HTTP %d (%d/%d) %s", r.status_code, attempt, self.retries, safe(url))
                wait = r.headers.get("Retry-After", "")
                if wait.isdigit():
                    self.sleep(int(wait))
                continue
            return r
        return None

    def load_robots(self):
        r = self._request(BASE + "/robots.txt")
        # Prudence : sans réponse claire (ou accès refusé), on ne collecte pas.
        if r is None or r.status_code in (401, 403):
            raise RobotsDisallowed("robots.txt illisible : collecte annulée")
        rp = RobotFileParser()
        rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        self.robots = rp
        self.delay = max(self.delay, float(rp.crawl_delay(USER_AGENT) or 0))

    def get(self, url):
        if self.robots is None:
            self.load_robots()
        if not self.robots.can_fetch(USER_AGENT, url):
            raise RobotsDisallowed(f"Interdit par robots.txt : {safe(url)}")
        r = self._request(url)
        if r is None or r.status_code != 200:
            log.error("Abandon de %s", safe(url))
            return None
        r.encoding = "utf-8"
        return r.text


def parse_list(html):
    """Liens des annonces de voitures présentes sur une page de liste."""
    links = {}
    for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
        url = encode(urljoin(BASE, a["href"]))
        m = AD_RE.search(urlsplit(url).path)
        if m:
            links[m.group(2)] = url
    return links


def find_ad_json(node):
    """Cherche le dictionnaire de l'annonce dans __NEXT_DATA__."""
    if isinstance(node, dict):
        if "price" in node and ("adParams" in node or "title" in node):
            return node
        node = list(node.values())
    if isinstance(node, list):
        for child in node:
            found = find_ad_json(child)
            if found:
                return found
    return None


def criteria(soup, ad):
    """{libellé normalisé: valeur}, depuis le JSON puis le HTML visible."""
    out = {}
    for p in ad.get("adParams") or []:
        if p.get("label") and p.get("value") not in (None, ""):
            out[norm(p["label"])] = str(p["value"]).strip()
    wanted = {"marque", "modele", "annee", "kilometrage", "carburant", "boite",
              "puissance fiscale", "finition", "type de prix"}
    strings = [s.strip() for s in soup.stripped_strings]
    for label, value in zip(strings, strings[1:]):
        key = norm(label)
        if key in wanted and norm(value) not in wanted:
            out.setdefault(key, value)
    return out


def to_int(value, low, high):
    digits = re.sub(r"\D", "", str(value if value is not None else ""))
    return int(digits) if digits and low <= int(digits) <= high else ""


def parse_ad(html, url):
    soup = BeautifulSoup(html, "html.parser")
    script = soup.find("script", id="__NEXT_DATA__")
    try:
        ad = find_ad_json(json.loads(script.string)) or {}
    except (AttributeError, TypeError, ValueError):
        ad = {}
    c = criteria(soup, ad)
    m = AD_RE.search(urlsplit(url).path)

    price = ad.get("price")
    if price is None:
        meta = soup.find("data", value=True) or soup.find(attrs={"itemprop": "price"})
        price = (meta.get("value") or meta.get("content")) if meta else None
    if price is None:
        h1 = soup.find("h1")
        block = h1.parent.get_text(" ", strip=True) if h1 else ""
        found = re.search(r"(\d[\d\s.,]*)\s*(?:DT|TND)\b", block)
        price = found.group(1) if found else None

    publisher = ad.get("publisher") or {}
    shop = publisher.get("isShop")
    seller = {True: "professionnel", False: "particulier"}.get(shop, "non précisé")

    return {
        "id": m.group(2),
        "marque": c.get("marque", ""), "modele": c.get("modele", ""),
        "annee": to_int(c.get("annee"), 1950, time.localtime().tm_year + 1),
        "kilometrage": to_int(c.get("kilometrage"), 0, 2_000_000),
        "carburant": c.get("carburant", ""), "boite": c.get("boite", ""),
        "ville": VILLES.get(m.group(1), m.group(1).replace("-", " ").title()),
        "puissance_fiscale": to_int(c.get("puissance fiscale"), 1, 60),
        "finition": c.get("finition", ""), "type_vendeur": seller,
        "type_prix": c.get("type de prix", "non précisé"),
        # Les prix hors bornes (35 DT, 20537582 DT...) sont des saisies erronées.
        "prix": to_int(price, 1000, 5_000_000),
    }


def scrape(client, out, max_pages=None):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)  # crée Data/ si besoin
    if client.robots is None:
        client.load_robots()  # avant de créer le fichier
    seen = set()
    new_file = not out.exists() or out.stat().st_size == 0
    if not new_file:  # reprise après interruption
        with out.open(newline="", encoding="utf-8-sig") as f:
            seen = {row["id"] for row in csv.DictReader(f)}
    stats = {"pages": 0, "annonces": 0, "pages_echouees": [], "annonces_echouees": []}
    listed, failures, page = set(), 0, 0
    with out.open("a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, FIELDS)
        if new_file:
            writer.writeheader()
        while max_pages is None or page < max_pages:
            page += 1
            html = client.get(LIST_URL.format(page))
            if html is None:
                stats["pages_echouees"].append(page)
                failures += 1
                if failures >= 5:  # panne durable : on évite une boucle infinie
                    log.error("5 pages en échec de suite, arrêt")
                    break
                continue
            failures = 0
            links = parse_list(html)
            fresh = {k: v for k, v in links.items() if k not in listed}
            if not fresh:
                log.info("Page %d sans nouvelle annonce : fin de la pagination", page)
                if page == 2:
                    log.warning("La page 2 n'apporte rien : vérifier que ?page=N est bien "
                                "pris en compte sans JavaScript")
                break
            listed.update(fresh)
            stats["pages"] += 1
            log.info("Page %d : %d annonces", page, len(fresh))
            for ad_id, url in fresh.items():
                if ad_id in seen:
                    continue
                try:
                    body = client.get(url)
                    if body is None:
                        stats["annonces_echouees"].append(ad_id)
                        continue
                    row = parse_ad(body, url)
                except Exception as e:  # une annonce défectueuse ne bloque rien
                    log.error("Annonce ignorée %s : %s", ad_id, type(e).__name__)
                    stats["annonces_echouees"].append(ad_id)
                    continue
                writer.writerow(row)
                f.flush()
                seen.add(ad_id)
                stats["annonces"] += 1
    return stats


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--max-pages", type=int)
    p.add_argument("--delay", type=float, default=3.0)
    p.add_argument("--out", default=str(DEFAULT_OUT))
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        stats = scrape(Client(delay=max(a.delay, 1.0)), a.out, a.max_pages)
    except RobotsDisallowed as e:
        raise SystemExit(str(e))
    log.info("Bilan : %s", json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()