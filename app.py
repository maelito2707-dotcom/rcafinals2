import io, os, json, hmac, base64
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, session, send_file, url_for, flash
import live
from db import cursor, cle, nom_prenom

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
MOT_DE_PASSE = os.environ["ADMIN_PASSWORD"]
app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SECURE=bool(os.getenv("RENDER")))
app.config.update(MAX_FORM_MEMORY_SIZE=64 * 1024 * 1024, MAX_CONTENT_LENGTH=64 * 1024 * 1024)  # export avec photos intégrées
CHAMPS = ["id_competition", "d1", "d2", "d3", "m1", "m2", "m3"]

@app.before_request
def proteger():
    if request.endpoint not in ("login", "static") and not session.get("ok"):
        if request.path.startswith("/api/"):
            return jsonify(erreur="Session expirée, reconnectez-vous."), 401
        return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if hmac.compare_digest(request.form.get("mdp", "").encode(), MOT_DE_PASSE.encode()):
            session["ok"] = True
            return redirect(url_for("finales"))
        flash("Mot de passe incorrect.")
    return render_template("login.html")

@app.route("/")
def finales():
    return render_template("finales.html", courses=live.COURSES, categories=live.CATEGORIES, anciennes=live.ANCIENNES)

@app.route("/parametres", methods=["GET", "POST"])
def parametres():
    with cursor() as cur:
        if request.method == "POST":
            v = [request.form.get(c, "").strip() for c in CHAMPS]
            if all(x.isdigit() or not x for x in v):
                cur.execute("UPDATE parametres SET " + ",".join(f"{c}=%s" for c in CHAMPS) + " WHERE id=1", v)
                flash("Paramètres enregistrés.")
            else:
                flash("Les identifiants doivent contenir uniquement des chiffres.")
        cur.execute("SELECT * FROM parametres WHERE id=1")
        p = cur.fetchone() or {}
    return render_template("parametres.html", p=p, categories=live.CATEGORIES)

def identifiants(p, f):
    try:
        i = live.COURSES.index(f["course"])
        c = live.CATEGORIES.index(live.categorie_canonique(f["categorie"]))
        epreuve = live.EPREUVES[f["genre"]][i]
    except (KeyError, ValueError, TypeError):
        raise live.ErreurLive("Finale invalide.")
    compet, catid = p["id_competition"], p[f["genre"][0] + str(c + 1)]
    if not compet or not catid:
        raise live.ErreurLive("Renseignez l'ID compétition et l'ID de cette catégorie dans Paramètres.")
    return compet, catid, epreuve

def trouver(cur, ligne, index):
    if ligne["iuf"]:
        cur.execute("SELECT id FROM nageurs WHERE iuf=%s", (ligne["iuf"],))
        r = cur.fetchone()
        if r:
            return r["id"]
    ids = index.get(cle(ligne["nom"], ligne["club"]), [])  # exact et unique, sinon non reconnu
    return ids[0] if len(ids) == 1 else None

def index_nageurs(cur, iuf):
    cur.execute("SELECT id, nom, prenom, club, iuf FROM nageurs")
    index = {}
    for n in cur.fetchall():
        if not (iuf and n["iuf"]):  # deux iuf différents = deux personnes
            index.setdefault(cle(n["nom"], n["prenom"], n["club"]), []).append(n["id"])
    return index

@app.route("/api/recuperer", methods=["POST"])
def recuperer():
    f = request.get_json(silent=True) or {}
    try:
        with cursor() as cur:
            cur.execute("SELECT * FROM parametres WHERE id=1")
            compet, catid, epreuve = identifiants(cur.fetchone(), f)
            cur.execute("SELECT 1 FROM finales WHERE competition=%s AND epreuve_id=%s AND categorie_id=%s", (compet, epreuve, catid))
            if cur.fetchone() and not f.get("actualiser"):
                return jsonify(deja=True, inconnus=[])
        lignes = live.recuperer_finale(compet, catid, epreuve)
        inconnus = []
        with cursor() as cur:
            cur.execute("""INSERT INTO finales (course,genre,categorie,epreuve_id,categorie_id,competition) VALUES (%s,%s,%s,%s,%s,%s)
                ON CONFLICT (competition,epreuve_id,categorie_id) DO UPDATE SET recupere_le=now(), categorie=EXCLUDED.categorie RETURNING id""",
                (f["course"], f["genre"], live.categorie_canonique(f["categorie"]), epreuve, catid, compet))
            fid = cur.fetchone()["id"]
            cur.execute("DELETE FROM participants_finales WHERE finale_id=%s", (fid,))
            for l in lignes:
                nid = trouver(cur, l, index_nageurs(cur, l["iuf"]))
                if not nid:
                    inconnus.append(f'{l["nom"]} ({l["club"]})')
                cur.execute("""INSERT INTO participants_finales (finale_id,nageur_id,plot,temps,nom_liveffn,club_liveffn,iuf)
                    VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (finale_id,plot) DO NOTHING""",
                    (fid, nid, l["plot"], l["temps"], l["nom"], l["club"], l["iuf"]))
        return jsonify(deja=False, inconnus=inconnus)
    except live.ErreurLive as e:
        return jsonify(erreur=str(e), bloque=e.bloque), 502

def charger(cur, choix):
    cur.execute("SELECT * FROM parametres WHERE id=1")
    p, res = cur.fetchone(), []
    for f in choix:
        try:
            compet, catid, epreuve = identifiants(p, f)
        except live.ErreurLive:
            continue
        cur.execute("SELECT id FROM finales WHERE competition=%s AND epreuve_id=%s AND categorie_id=%s", (compet, epreuve, catid))
        fin = cur.fetchone()
        if not fin:
            continue
        cur.execute("""SELECT pf.*, n.nom, n.prenom, n.club, n.photo_url, n.annee_naissance FROM participants_finales pf
            LEFT JOIN nageurs n ON n.id=pf.nageur_id WHERE finale_id=%s ORDER BY plot""", (fin["id"],))
        nageurs = []
        for r in cur.fetchall():
            nom, prenom = (r["nom"], r["prenom"]) if r["nageur_id"] else nom_prenom(r["nom_liveffn"])
            nageurs.append({"id": r["nageur_id"], "plot": str(r["plot"]), "nom": nom, "prenom": prenom,
                "club": r["club"] or r["club_liveffn"], "temps": r["temps"], "age": "",
                "annee": r["annee_naissance"] or "", "photo": r["photo_url"] or ""})
        abbr = f["course"].replace("NAGE LIBRE", "NL").replace("BRASSE", "BR")
        res.append({"epreuve": f'{abbr} - {f["genre"].title()} - {live.categorie_canonique(f["categorie"])}', "nageurs": nageurs})
    return res

@app.route("/controle")
def controle():
    return render_template("controle.html")

@app.route("/verification")
def ancienne_verification():
    return redirect(url_for("controle"), code=301)

@app.route("/sans-photo")
def sans_photo():
    return render_template("sans_photo.html")

@app.route("/api/finales", methods=["POST"])
def api_finales():  # lecture seule
    with cursor() as cur:
        return jsonify(charger(cur, request.get_json(silent=True) or []))

@app.route("/api/nageurs")
def api_nageurs():
    with cursor() as cur:
        cur.execute("""SELECT n.id, n.nom, n.prenom, n.club, n.annee_naissance AS annee, COALESCE(n.photo_url,'') AS photo,
            ARRAY(SELECT numero FROM photos_nageurs p WHERE p.nageur_id=n.id ORDER BY cree_le) AS photos
            FROM nageurs n ORDER BY n.nom, n.prenom""")
        return jsonify(cur.fetchall())

@app.route("/api/photo", methods=["POST"])
def api_photo():
    """action : associer (ajoute), remplacer (la principale), retirer."""
    d = request.get_json(silent=True) or {}
    nid, num, action = d.get("id"), str(d.get("numero", "")).strip(), d.get("action", "associer")
    if not isinstance(nid, int) or (not num and action != "retirer") or "/" in num and not num.startswith("http"):
        return jsonify(erreur="Choisissez un nageur et saisissez un nom de photo valide."), 400
    with cursor() as cur:
        cur.execute("SELECT photo_url FROM nageurs WHERE id=%s FOR UPDATE", (nid,))
        n = cur.fetchone()
        if not n:
            return jsonify(erreur="Nageur introuvable."), 404
        ancienne = n["photo_url"] or ""
        ajout = "INSERT INTO photos_nageurs (nageur_id,numero) VALUES (%s,%s) ON CONFLICT DO NOTHING"
        if action == "retirer":
            cur.execute("DELETE FROM photos_nageurs WHERE nageur_id=%s AND numero=%s", (nid, num))
            if ancienne == num:
                cur.execute("""UPDATE nageurs SET photo_url=COALESCE((SELECT numero FROM photos_nageurs WHERE nageur_id=%s
                    ORDER BY cree_le DESC LIMIT 1),'') WHERE id=%s""", (nid, nid))
            return jsonify(ok=True, doublon=[])
        if action == "remplacer":
            cur.execute("DELETE FROM photos_nageurs WHERE nageur_id=%s AND numero=%s", (nid, ancienne))
        elif ancienne:
            cur.execute(ajout, (nid, ancienne))
        cur.execute(ajout, (nid, num))
        cur.execute("UPDATE nageurs SET photo_url=%s WHERE id=%s", (num, nid))
        cur.execute("""SELECT n.nom || ' ' || n.prenom AS qui FROM photos_nageurs p JOIN nageurs n ON n.id=p.nageur_id
            WHERE p.numero=%s AND n.id<>%s""", (num, nid))
        return jsonify(ok=True, doublon=[r["qui"] for r in cur.fetchall()])

@app.route("/photo")
def photo():
    return render_template("photo.html")

@app.route("/nageurs")
def nageurs():
    return render_template("nageurs.html")

def photo_par_defaut():
    """static/RCA_PHOTO.jpg intégrée au HTML (autonome) ; sinon chemin relatif RCA_PHOTO.jpg à côté de l'export."""
    envoyee = request.form.get("rca", "")  # trouvée dans le dossier de photos lié sur la page Contrôle
    if envoyee.startswith("data:image/"):
        return envoyee
    chemin = os.path.join(app.root_path, "static", "RCA_PHOTO.jpg")
    if os.path.isfile(chemin):
        with open(chemin, "rb") as f:
            return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()
    return "RCA_PHOTO.jpg"

@app.route("/export", methods=["POST"])
def export():
    """Utilise uniquement les données de la page de vérification : ni base, ni LiveFFN."""
    try:
        data = json.loads(request.form["donnees"])
        for f in data:
            par_plot = {int(n["plot"]): n for n in f["nageurs"]}
            vide = dict(nom="", prenom="", club="", temps="", age="", photo="default")
            f["nageurs"] = [{**vide, **par_plot.get(i, {}), "plot": str(i)} for i in range(1, 7)]
        assert data
    except (KeyError, ValueError, TypeError, AssertionError):
        return "Aucune finale valide à exporter.", 400
    with open(os.path.join(app.root_path, "templates/export_presentation.html"), encoding="utf-8") as h:
        page = h.read().replace("__RCA_PHOTO__", photo_par_defaut()).replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))
    return send_file(io.BytesIO(page.encode()), mimetype="text/html", as_attachment=True,
                     download_name=f"presentation_{datetime.now():%Y%m%d_%H%M%S}.html")

if __name__ == "__main__":
    app.run()
