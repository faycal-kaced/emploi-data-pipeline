import json
import os

import psycopg
from dotenv import load_dotenv
from psycopg.types.json import Jsonb

# On récupère les identifiants dans le fichier .env
load_dotenv()

fichier = "data/raw/adzuna_fr_data_engineer_p1.json"

# On lit les offres du fichier
with open(fichier, encoding="utf-8") as f:
    offres = json.load(f)["results"]
print(len(offres), "offres lues")

# Requête d'insertion. Si l'offre est déjà là, on la met à jour
# (comme ça on peut relancer le script sans créer de doublons)
requete_sql = """
INSERT INTO raw.offres (source, offre_id, requete, payload)
VALUES (%s, %s, %s, %s)
ON CONFLICT (source, offre_id)
DO UPDATE SET payload = EXCLUDED.payload, charge_le = now()
"""

# Connexion à PostgreSQL (le conteneur Docker)
conn = psycopg.connect(
    host="127.0.0.1",
    port=5432,
    user=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    dbname=os.environ["POSTGRES_DB"],
)

cur = conn.cursor()

for offre in offres:
    # l'id d'Adzuna est un nombre, la colonne offre_id attend du texte
    cur.execute(requete_sql, ("adzuna", str(offre["id"]), "data engineer", Jsonb(offre)))

# Sans commit, rien n'est enregistré
conn.commit()
cur.close()
conn.close()

print(len(offres), "offres chargées dans raw.offres")