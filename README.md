# Pipeline Emploi Data

Pipeline de données ELT qui collecte chaque jour les offres d'emploi du secteur data en France, les stocke dans PostgreSQL, puis les transforme pour analyser les compétences, les niveaux et les salaires demandés par le marché.

> **Statut : projet en cours de construction.** La collecte, le stockage brut et la couche de nettoyage dbt fonctionnent. Le modèle en étoile, l'extraction de compétences, l'orchestration et le tableau de bord sont en cours de développement (voir la feuille de route).

## Objectif

Répondre à des questions concrètes sur le marché de l'emploi data :

- Quelles compétences sont les plus demandées (Python, SQL, Spark, dbt, Airflow...) ?
- Quelle est la répartition des offres par niveau (junior, confirmé, senior) ?
- Quelles régions et quelles entreprises recrutent le plus ?
- Quels salaires sont affichés, et pour quels postes ?

Le projet est aussi un exercice de data engineering de bout en bout : collecte par API, stockage brut, transformation versionnée et testée, automatisation, qualité du code.

## Architecture

```
SOURCES                  INGESTION                 STOCKAGE (PostgreSQL)
API Adzuna          ──►  Python (httpx)       ──►  raw.offres  (JSONB brut)
                         config YAML                    │
                                                        ▼
                                                 TRANSFORMATION (dbt)
                                                 staging.stg_offres
                                                 staging.stg_offres_enrichies
                                                        │
                                                        ▼
                                                 marts (modèle en étoile)
                                                 fait_offre · dim_entreprise
                                                 dim_localisation · dim_date
                                                 dim_competence · offre_competence
                                                        │
                                                        ▼
                                                 Metabase (tableau de bord)

Airflow orchestre le tout · dbt test valide les données ·
GitHub Actions teste le code · Docker Compose fait tourner l'ensemble
```

Les schémas PostgreSQL séparent les couches : `raw` (données brutes), `staging` (données nettoyées et typées), `marts` (tables d'analyse).

## Technologies et choix

| Technologie | Rôle | Pourquoi |
|---|---|---|
| **API Adzuna** | Source des offres | Agrège plusieurs sites d'emploi, renvoie du JSON propre, accès par clé |
| **Python 3.12** (httpx, psycopg 3, PyYAML, python-dotenv) | Ingestion | Langage standard du data engineering, bibliothèques simples |
| **PostgreSQL 16** (JSONB) | Stockage | Chaque offre est gardée telle quelle : un changement de format de l'API ne fait rien perdre |
| **ELT** | Approche | On charge le brut d'abord, on transforme ensuite, donc on peut tout recalculer sans rappeler l'API |
| **Upsert** `(source, offre_id)` | Idempotence | Le script peut être relancé sans doublons, et une deuxième source peut être ajoutée sans conflit |
| **dbt** | Transformation | Transformations en SQL versionnées, testables, documentées |
| **Docker Compose** | Infrastructure | La base démarre avec une commande, sur n'importe quelle machine |
| **uv** | Environnement Python | Création rapide d'un environnement isolé et reproductible |
| **Git et GitHub** | Versionnement | Historique des changements |

Prévus : **spaCy** (extraction de compétences), **Airflow** (orchestration quotidienne), **Metabase** (tableau de bord), **pytest**, **ruff** et **GitHub Actions** (qualité du code).

## Structure du dépôt

```
.
├── config/
│   └── requetes.yml            # Métiers recherchés, durée, taille de page
├── ingestion/
│   ├── charger_json.py         # Charge un fichier JSON dans raw.offres
│   └── extraire_adzuna.py      # Appelle l'API Adzuna et charge raw.offres
├── sql/
│   └── 001_init.sql            # Création des schémas et de raw.offres
├── dbt/
│   ├── dbt_project.yml
│   ├── profiles.yml            # Lit les identifiants dans l'environnement
│   ├── macros/                 # Noms de schémas personnalisés
│   └── models/staging/         # stg_offres, stg_offres_enrichies
├── docker-compose.yml          # PostgreSQL
├── requirements.txt
└── .env.example                # Noms des variables, sans valeurs
```

## Installation

**Prérequis** : Docker, Python 3.12, [uv](https://docs.astral.sh/uv/), et une clé gratuite sur [developer.adzuna.com](https://developer.adzuna.com).

```bash
# 1. Récupérer le projet
git clone git@github.com:faycal-kaced/emploi-data-pipeline.git
cd emploi-data-pipeline

# 2. Environnement Python
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt

# 3. Configuration : copier le modèle, puis remplir les valeurs dans .env
cp .env.example .env

# 4. Démarrer PostgreSQL
docker compose up -d

# 5. Créer les schémas et la table raw.offres
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < sql/001_init.sql
```

## Utilisation

```bash
# Collecter les offres (1 page par métier défini dans config/requetes.yml)
python ingestion/extraire_adzuna.py

# Transformer avec dbt
set -a; source .env; set +a
cd dbt
dbt run --profiles-dir .
```

> Le fichier `.env` contient les secrets et n'est jamais versionné. Une clé Adzuna de test est limitée à 25 appels : la collecte est donc volontairement limitée à une page par métier.

## Premières mesures (décembre 2026)

Sur les premières données collectées (10 métiers, une page chacun) :

- **422 offres uniques** après fusion des doublons.
- **68 %** des offres ont un titre de poste data ; le reste est écarté par un indicateur `est_data` calculé dans dbt.
- **56 %** des postes data n'ont pas de niveau lisible dans le titre : le niveau sera complété à partir du nombre d'années d'expérience de la description.
- Peu d'offres affichent un salaire, donc les analyses de salaire reposeront sur un sous-ensemble.

## Feuille de route

- [x] PostgreSQL dans Docker, schémas `raw` / `staging` / `marts`
- [x] Chargement idempotent dans `raw.offres` (JSONB, upsert)
- [x] Configuration des recherches en YAML
- [x] Extracteur Adzuna multi-métiers
- [x] Modèles dbt de staging (typage, indicateur `est_data`, type de poste, niveau depuis le titre)
- [ ] Niveau estimé à partir de la description (années d'expérience)
- [ ] Pagination, nouvelles tentatives et validation des données (Pydantic)
- [ ] Modèle en étoile dans `marts` et tests dbt
- [ ] Extraction de compétences (spaCy, référentiel ROME de France Travail)
- [ ] Orchestration quotidienne (Airflow)
- [ ] Tests (pytest), lint (ruff) et intégration continue (GitHub Actions)
- [ ] Tableau de bord (Metabase)
- [ ] Deuxième source : API Offres d'emploi de France Travail, dès que l'accès est ouvert
- [ ] Bonus : export Parquet et traitement PySpark

## Sécurité

- Aucun secret dans le dépôt : les identifiants sont lus depuis `.env`, ignoré par Git.
- `.env.example` ne contient que les noms des variables.
- PostgreSQL n'écoute que sur `127.0.0.1`.
- Un mot de passe avait été écrit par erreur dans `docker-compose.yml` ; il a été remplacé par une variable d'environnement et régénéré.

## Auteur

Fayçal Kaced
GitHub : [faycal-kaced](https://github.com/faycal-kaced)