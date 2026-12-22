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
Le numéro saisi est le nom du fichier sans extension : `1234` donne `PHOTOS/1234.jpg` (png, jpg, jpeg en minuscules).
Une photo nommée IMG_1234.jpg demande de saisir IMG_1234.
La présentation exportée a besoin, comme avant, de ces fichiers à côté d'elle : PHOTOS/, confettis2.html, tetspencarte.html,
nouveau_manege.html, video.webm, etiquette1.png (absents du ZIP fourni).
Pour voir les vignettes dans l'application, placez les photos dans `static/PHOTOS/`. Attention : ce dossier est accessible sans mot de passe.
