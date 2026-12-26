-- Ajoute uniquement : aucune suppression. Peut être relancé sans risque.
BEGIN;
CREATE TABLE IF NOT EXISTS nageurs (id SERIAL PRIMARY KEY, nom TEXT NOT NULL, prenom TEXT NOT NULL DEFAULT '', club TEXT, photo_url TEXT);
ALTER TABLE nageurs ADD COLUMN IF NOT EXISTS iuf TEXT, ADD COLUMN IF NOT EXISTS annee_naissance TEXT, ADD COLUMN IF NOT EXISTS nationalite TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS nageurs_iuf_uniq ON nageurs(iuf);
CREATE TABLE IF NOT EXISTS photos_nageurs (id SERIAL PRIMARY KEY, nageur_id INTEGER NOT NULL REFERENCES nageurs(id), numero TEXT NOT NULL,
  cree_le TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE (nageur_id, numero));
CREATE TABLE IF NOT EXISTS parametres (id INTEGER PRIMARY KEY CHECK (id = 1), id_competition TEXT DEFAULT '',
  d1 TEXT DEFAULT '', d2 TEXT DEFAULT '', d3 TEXT DEFAULT '', m1 TEXT DEFAULT '', m2 TEXT DEFAULT '', m3 TEXT DEFAULT '');
DO $$ BEGIN
 IF to_regclass('competitions') IS NOT NULL THEN
  INSERT INTO parametres SELECT 1, id_compet::text,
   id_cats->'dames'->>'Benjamins et moins', id_cats->'dames'->>'Juniors 1 et 2', id_cats->'dames'->>'Juniors 3 et plus',
   id_cats->'messieurs'->>'Benjamins et moins', id_cats->'messieurs'->>'Juniors 1 et 2', id_cats->'messieurs'->>'Juniors 3 et plus'
  FROM competitions ORDER BY id DESC LIMIT 1 ON CONFLICT DO NOTHING;
 END IF;
END $$;
INSERT INTO parametres (id) VALUES (1) ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS finales (id SERIAL PRIMARY KEY, course TEXT NOT NULL, genre TEXT NOT NULL, categorie TEXT NOT NULL,
  epreuve_id INTEGER NOT NULL, categorie_id TEXT NOT NULL, competition TEXT NOT NULL, recupere_le TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (competition, epreuve_id, categorie_id));
CREATE TABLE IF NOT EXISTS participants_finales (id SERIAL PRIMARY KEY, finale_id INTEGER NOT NULL REFERENCES finales(id) ON DELETE CASCADE,
  nageur_id INTEGER REFERENCES nageurs(id), plot INTEGER NOT NULL, temps TEXT, nom_liveffn TEXT, club_liveffn TEXT, iuf TEXT, UNIQUE (finale_id, plot));
COMMIT;
