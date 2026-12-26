# Finales natation

## 0. Urgent
L'ancien code contenait le mot de passe PostgreSQL en clair : changez-le (ou supprimez cette base après transfert), il reste dans l'historique Git.
L'ancien `live.py` écrivait dans une base **Render**, pas Neon. Si vos photos y sont, copiez-les vers Neon AVANT la migration :
    pg_dump --no-owner --no-privileges "URL_RENDER" > sauvegarde.sql
    psql "URL_NEON" -f sauvegarde.sql

## 1. Migration puis import (depuis votre ordinateur, une fois)
    pip install -r requirements.txt
    export DATABASE_URL='postgresql://...neon...?sslmode=require'     # PowerShell : $env:DATABASE_URL='...'
    psql "$DATABASE_URL" -f migration.sql     # ou coller le fichier dans le SQL Editor de Neon
    python importer_nageurs.py 91495

## 2. Render
- Build : `pip install -r requirements.txt`
- Start : `gunicorn app:app`
- Variables : `DATABASE_URL` (Neon), `SECRET_KEY` (longue chaîne aléatoire), `ADMIN_PASSWORD`

Poussez le contenu de ce dossier sur GitHub (à la place de l'ancien, `templates/index.html` supprimé), puis Manual Deploy.
Si Render a un « Root Directory », il doit désigner le dossier contenant `app.py`.

## 3. Photos
Les photos ne sont jamais envoyées au serveur : seul leur nom (ex. `IMG_4582.jpg`, extension comprise) est enregistré dans Neon.
- Page **Photographe** (téléphone) : « Prendre une photo » ou « Choisir dans la galerie », puis recherche du nageur et « Associer la photo ».
  Sur iPhone, l'appareil photo renvoie souvent le nom générique `image.jpg` : saisissez alors le vrai nom, ou passez par la galerie.
- Page **Contrôle** (ordinateur) : « Lier un dossier de photos » (ou « Choisir des photos ») retrouve les images en local, par nom.
  Les images liées sont réduites (800 px) et intégrées au fichier HTML exporté, qui reste autonome pour les photos.
  Sans dossier lié, l'export cherche `PHOTOS/<nom>` à côté du fichier, comme avant.
- Les anciens noms sans extension (`1234`) restent compris (`PHOTOS/1234.png|jpg|jpeg`).
- L'ancienne adresse `/verification` redirige vers `/controle`.
Autres fichiers à garder à côté de la présentation : `confettis2.html`, `tetspencarte.html`, `nouveau_manege.html`, `video.webm`, `etiquette1.png`.
