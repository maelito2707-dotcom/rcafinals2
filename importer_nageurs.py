"""Import unique : python importer_nageurs.py ID_COMPETITION"""
import sys
from urllib.parse import urlparse, parse_qs
import requests
from bs4 import BeautifulSoup
from db import cursor, cle, nom_prenom

def recuperer_nageurs(compet):
    r = requests.get(f"https://www.liveffn.com/cgi-bin/startlist.php?competition={compet}&langue=fra&go=detail&action=participant",
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    r.raise_for_status()
    for li in BeautifulSoup(r.text, "html.parser").select("#myList > li"):
        lien = li.select_one(".nageur a")
        if not lien:
            continue
        txt = lambda s: li.select_one(s).get_text(strip=True) if li.select_one(s) else ""
        yield {"complet": lien.get_text(strip=True), "annee": txt(".naissance"), "nat": txt(".nationalite"), "club": txt(".structure"),
               "iuf": parse_qs(urlparse(lien.get("href", "")).query).get("iuf", [""])[0]}

def main(compet):
    nageurs = list(recuperer_nageurs(compet))
    if not nageurs:
        sys.exit("Aucun nageur trouvé : vérifiez l'ID. Rien n'a été modifié.")
    ignores = 0
    with cursor() as cur:
        cur.execute("SELECT id, nom, prenom, club FROM nageurs WHERE iuf IS NULL")
        anciens = {}
        for a in cur.fetchall():
            anciens.setdefault(cle(a["nom"], a["prenom"], a["club"]), []).append(a["id"])
        for n in nageurs:
            if not n["iuf"]:
                ignores += 1
                continue
            nom, prenom = nom_prenom(n["complet"])
            ids = anciens.get(cle(n["complet"], n["club"]), [])
            if len(ids) == 1:  # ancienne fiche certaine : on lui attribue l'iuf, la photo reste
                cur.execute("UPDATE nageurs SET iuf=%s WHERE id=%s AND NOT EXISTS (SELECT 1 FROM nageurs WHERE iuf=%s)",
                            (n["iuf"], ids.pop(), n["iuf"]))
            cur.execute("""INSERT INTO nageurs (iuf, nom, prenom, club, annee_naissance, nationalite, photo_url)
                VALUES (%s,%s,%s,%s,%s,%s,'') ON CONFLICT (iuf) DO UPDATE SET nom=EXCLUDED.nom, prenom=EXCLUDED.prenom,
                club=EXCLUDED.club, annee_naissance=EXCLUDED.annee_naissance, nationalite=EXCLUDED.nationalite""",
                (n["iuf"], nom, prenom, n["club"], n["annee"], n["nat"]))
    print(f"{len(nageurs) - ignores} nageurs importés ou mis à jour, {ignores} sans iuf ignorés.")

if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        sys.exit(__doc__)
    main(sys.argv[1])
