from urllib.parse import urlparse, parse_qs
import requests
from bs4 import BeautifulSoup

COURSES = ["50 NAGE LIBRE","100 NAGE LIBRE","200 NAGE LIBRE","400 NAGE LIBRE","800 NAGE LIBRE","1500 NAGE LIBRE",
           "50 DOS","100 DOS","200 DOS","50 BRASSE","100 BRASSE","200 BRASSE","50 PAP","100 PAP","200 PAP","100 4N","200 4N","400 4N"]
EPREUVES = {"messieurs": [51,52,53,54,55,56,61,62,63,71,72,73,81,82,83,90,91,92],
            "dames": [1,2,3,4,5,6,11,12,13,21,22,23,31,32,33,40,41,42]}
CATEGORIES = ["U13 et moins", "U14 - U15", "U16 et plus"]
# Anciens libellés (données déjà en base, sélections mémorisées dans le navigateur) : même position, mêmes cat_id.
ANCIENNES = {"Benjamins et moins": "U13 et moins", "Juniors 1 et 2": "U14 - U15", "Juniors 3 et plus": "U16 et plus"}
def categorie_canonique(libelle):
    return ANCIENNES.get(libelle, libelle)

class ErreurLive(Exception):
    def __init__(self, message, bloque=False):
        super().__init__(message)
        self.bloque = bloque

def recuperer_finale(compet, catid, epreuve):
    url = ("https://www.liveffn.com/cgi-bin/programme.php?"
           f"competition={compet}&langue=fra&cat_id={catid}&epr_id={epreuve}&typ_id=11")
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
    except requests.RequestException as e:
        raise ErreurLive(f"LiveFFN injoignable : {e}")
    if r.status_code in (403, 429):
        raise ErreurLive(f"LiveFFN refuse l'accès (HTTP {r.status_code}). Recherche arrêtée : attendez avant de reprendre.", True)
    if not r.ok:
        raise ErreurLive(f"Erreur LiveFFN HTTP {r.status_code}")
    tbody = BeautifulSoup(r.text, "html.parser").find("tbody", id="epr_")
    if not tbody:
        raise ErreurLive("Aucune liste trouvée (finale non publiée ou page modifiée).")
    lignes = []
    for tr in tbody.find_all("tr", class_=lambda c: c and "survol" in c):
        td = tr.find_all("td")
        if len(td) < 6:
            continue
        img = td[0].find("img")
        plot = img.get("src", "")[-5:-4] if img else ""
        lien = tr.find("a", href=lambda h: h and "iuf=" in h)
        club = td[4].find("nobr")
        if plot.isdigit():
            lignes.append({"plot": int(plot), "nom": td[1].get_text(strip=True),
                           "club": club.get_text(strip=True) if club else "", "temps": td[5].get_text(strip=True),
                           "iuf": parse_qs(urlparse(lien["href"]).query).get("iuf", [""])[0] if lien else ""})
    if not lignes:
        raise ErreurLive("Aucun participant lisible sur la page.")
    return lignes
