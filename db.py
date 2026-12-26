import os, re, unicodedata
from contextlib import contextmanager
import psycopg2
from psycopg2.extras import RealDictCursor

@contextmanager
def cursor():
    """Une transaction : commit si tout va bien, rollback sinon."""
    conn = psycopg2.connect(os.environ["DATABASE_URL"], cursor_factory=RealDictCursor)
    try:
        with conn, conn.cursor() as cur:
            yield cur
    finally:
        conn.close()

def cle(*textes):
    t = unicodedata.normalize("NFKD", " ".join(x or "" for x in textes))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t.encode("ascii", "ignore").decode().lower()).split())

def nom_prenom(complet):
    """'DE LA TOUR Marie' -> ('DE LA TOUR', 'Marie')"""
    mots = complet.split()
    i = next((i for i, m in enumerate(mots) if not m.isupper()), len(mots) - 1)
    i = max(i, 1)
    return " ".join(mots[:i]), " ".join(mots[i:])
