import os
import time

import httpx
import psycopg
import yaml
from dotenv import load_dotenv
from psycopg.types.json import Jsonb

load_dotenv()

with open("config/requetes.yml", encoding="utf-8") as f:
    config = yaml.safe_load(f)

requete_sql = """
INSERT INTO raw.offres (source, offre_id, requete, payload)
VALUES (%s, %s, %s, %s)
ON CONFLICT (source, offre_id)
DO UPDATE SET payload = EXCLUDED.payload, charge_le = now()
"""

conn = psycopg.connect(
    host="127.0.0.1",
    port=5432,
    user=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    dbname=os.environ["POSTGRES_DB"],
)
cur = conn.cursor()

page = 1
total = 0

for metier in config["metiers"]:
    url = "https://api.adzuna.com/v1/api/jobs/" + config["pays"] + "/search/" + str(page)

    parametres = {
        "app_id": os.environ["ADZUNA_APP_ID"],
        "app_key": os.environ["ADZUNA_APP_KEY"],
        "what": metier,
        "results_per_page": config["resultats_par_page"],
        "max_days_old": config["max_jours"],
        "sort_by": "date",
    }

    reponse = httpx.get(url, params=parametres, timeout=30)

    if reponse.status_code != 200:
        print(metier, ": erreur HTTP", reponse.status_code)
        continue

    offres = reponse.json()["results"]

    for offre in offres:
        cur.execute(requete_sql, ("adzuna", str(offre["id"]), metier, Jsonb(offre)))

    conn.commit()
    total = total + len(offres)
    print(metier, ":", len(offres), "offres chargées")

    time.sleep(1)

cur.close()
conn.close()
print("Total :", total, "offres")