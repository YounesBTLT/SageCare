# SageCare — Support ERP et assistant documentaire

SageCare centralise les demandes d’assistance sur les produits Sage. Un client peut rechercher une solution documentée, ouvrir un ticket et suivre sa résolution avec un technicien.

## Contexte du stage d’été

Ce projet de stage répond à deux besoins du support ERP. Le premier consiste à garder une trace des échanges, des affectations et des résolutions. Le second consiste à rendre les articles techniques consultables en langage naturel. L’assistant cite ses sources pour que le lecteur puisse vérifier les étapes proposées.

Projet académique indépendant, sans affiliation officielle à Sage.

[Installation](#configuration) · [Documentation technique](docs/README.md) · [Pipeline de connaissances](services/knowledge_pipeline/README.md)

## Fonctionnalités principales

- authentification sécurisée et gestion des sessions ;
- espaces adaptés aux rôles client, technicien et administrateur ;
- création, consultation, affectation et suivi des tickets ;
- gestion du statut, de la priorité, de la résolution et de l'historique ;
- pièces jointes et notifications ;
- consultation et recherche dans les articles Sage ;
- assistant RAG fondé sur ChromaDB et des embeddings multilingues ;
- collecte Selenium, validation, prétraitement, découpage et indexation des articles ;
- exécution locale du pipeline ou orchestration manuelle depuis Apache Airflow.

## Architecture

```text
Navigateur
   |
   v
Frontend React/Vite (5173)
   |
   v
API FastAPI (8000)
   |----------------------|
   v                      v
PostgreSQL (5433)     ChromaDB (stockage local)

Pipeline de données
Selenium -> CSV brut -> validation -> dataset RAG -> chunks -> index vectoriel
```

L'application est organisée en composants indépendants :

- le frontend fournit les interfaces métier ;
- FastAPI expose les services d'authentification, de tickets, d'administration, de notifications, d'articles et de recherche RAG ;
- PostgreSQL conserve les données applicatives ;
- ChromaDB conserve l'index vectoriel construit à partir du dataset validé ;
- Selenium collecte les articles de la base de connaissances ;
- Airflow orchestre le pipeline complet dans des conteneurs Docker.

## Technologies

| Domaine | Technologies principales |
|---|---|
| Frontend | React 18, TypeScript, Vite 6, React Router, Tailwind CSS, Material UI |
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy 2, Alembic |
| Données | PostgreSQL 16, ChromaDB, Sentence Transformers |
| Collecte et traitement | Selenium, pandas, scripts Python |
| Orchestration | Apache Airflow 3.3, Docker Compose |
| Tests | pytest, Vitest, Testing Library, TypeScript |

## Structure du dépôt

```text
SageCare/
├── apps/
│   ├── backend/      # API FastAPI et logique applicative
│   └── frontend/     # Application React et TypeScript
├── shared/python/    # Utilitaires Python partagés
├── data/             # Données brutes, traitées, archives et index local
├── database/         # Modèles, scripts PostgreSQL et migrations Alembic
├── services/
│   ├── airflow/      # Infrastructure Airflow et DAG du pipeline
│   └── knowledge_pipeline/ # Scraping, validation, préparation, chunks et index
├── infrastructure/scripts/ # Utilitaires d'exploitation
├── tests/            # Tests Python transverses
├── docker-compose.yml
├── requirements.txt
└── README.md
```

Les données persistantes sont placées sous `data/`. Les fichiers d'environnement, secrets et volumes d'exécution ne doivent pas être versionnés.

## Prérequis

Pour le démarrage recommandé avec Docker :

- Docker Desktop avec Docker Compose ;
- au moins 8 Go de mémoire disponibles pour l'ensemble des services ;
- des ports hôte libres, par défaut `5173`, `8000` et `5433`.

Pour une exécution locale hors Docker :

- Python 3.12 ;
- Node.js 22 ;
- pnpm 10 ;
- PostgreSQL 16 ;
- Google Chrome si le scraping utilise un pilote local.

## Configuration

Depuis une nouvelle copie du dépôt, à la racine, utiliser PowerShell. Conserver les fichiers locaux déjà configurés.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
if (!(Test-Path apps/backend/.env)) { Copy-Item apps/backend/.env.example apps/backend/.env }
if (!(Test-Path apps/frontend/.env)) { Copy-Item apps/frontend/.env.example apps/frontend/.env }
```

Dans `.env`, renseigner `SAGECARE_POSTGRES_PASSWORD` et `JWT_SECRET_KEY` avec deux valeurs aléatoires distinctes (32 octets ou plus chacune, encodés en hexadécimal). Pour une exécution hors Docker, reporter le mot de passe dans `DATABASE_URL` et configurer la clé JWT dans `apps/backend/.env`.

Le suivi des tickets fonctionne sans fournisseur IA. Pour activer l’assistant, préparer l’index selon le [guide Airflow](services/airflow/README.md), puis configurer `RAG_ENABLED`, le fournisseur et sa clé dans `apps/backend/.env`. Le dépôt ne contient ni comptes préchargés ni index de démonstration.

### Variables principales

| Variable | Usage |
|---|---|
| `SAGECARE_POSTGRES_DB` | Nom de la base applicative |
| `SAGECARE_POSTGRES_USER` | Utilisateur PostgreSQL |
| `SAGECARE_POSTGRES_PASSWORD` | Mot de passe PostgreSQL |
| `DATABASE_URL` | Connexion SQLAlchemy à PostgreSQL |
| `JWT_SECRET_KEY` | Signature des jetons d'authentification |
| `CORS_ORIGINS` | Origines autorisées par l'API |
| `SAGECARE_FRONTEND_PORT` | Port hôte du frontend, `5173` par défaut |
| `SAGECARE_API_PORT` | Port hôte de l'API, `8000` par défaut |
| `SAGECARE_POSTGRES_PORT` | Port hôte PostgreSQL, `5433` par défaut |
| `RAG_ENABLED` | Activation du service RAG |
| `LLM_PROVIDER` | Fournisseur de modèle de langage utilisé par le backend |
| `LLM_API_KEY` | Clé du fournisseur de modèle de langage |
| `SAGE_EMBEDDING_MODEL` | Modèle utilisé pour les embeddings |
| `SAGE_CHROMA_COLLECTION` | Collection ChromaDB cible |
| `SELENIUM_REMOTE_URL` | Adresse du navigateur Selenium distant, si utilisé |

Consulter les modèles complets dans [.env.example](.env.example), [apps/backend/.env.example](apps/backend/.env.example), [apps/frontend/.env.example](apps/frontend/.env.example) et [services/airflow/.env.example](services/airflow/.env.example).

Ne jamais placer de secret réel dans un fichier suivi par Git. Les clés et mots de passe doivent rester dans les fichiers `.env` locaux ou dans un gestionnaire de secrets adapté à l'environnement de déploiement.

## Démarrage avec Docker Compose

Depuis la racine du projet :

```powershell
docker volume create sagecare-vector-store-data
docker compose config --quiet
docker compose build sagecare-api frontend
docker compose up -d --wait sagecare-postgres
docker compose run --rm sagecare-api alembic upgrade head
docker compose up -d --wait sagecare-api frontend
docker compose ps
```

Services accessibles :

- application : `http://localhost:5173` ;
- API : `http://localhost:8000` ;
- documentation OpenAPI : `http://localhost:8000/docs` ;
- PostgreSQL : `localhost:5433`.

Vérifier la connexion de bout en bout via [le diagnostic PostgreSQL](http://localhost:5173/api/v1/health/database). Le champ `status` doit valoir `ok`. Le [diagnostic RAG](http://localhost:8000/api/v1/health/rag) peut indiquer `degraded` tant que l’assistant est désactivé.

### Restaurer les articles depuis un CSV

Le dépôt inclut [le CSV des 418 articles](data/processed/sage_articles_rag.csv). Après les migrations, sur une base neuve, exécuter les commandes suivantes depuis la racine du dépôt.

```powershell
docker compose cp data/processed/sage_articles_rag.csv sagecare-postgres:/tmp/sage_articles_rag.csv
docker compose cp database/scripts/restore_articles.sql sagecare-postgres:/tmp/restore_articles.sql
docker compose exec -T sagecare-postgres sh -c 'psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /tmp/restore_articles.sql'
docker compose exec -T sagecare-postgres sh -c 'psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT count(*) FROM public.sage_articles"'
```

La sauvegarde de décembre 2026 contient 418 articles. La colonne `id` du CSV
contient l’identifiant documentaire utilisé par le pipeline RAG et `postgres_id`
conserve la clé primaire de PostgreSQL. La restauration conserve aussi les dates
et les champs vides. Un conflit de clé annule l’import. Pour reconstruire
l’index de recherche à partir du CSV, reprendre le pipeline à l’étape de découpage.

### Journaux

```powershell
docker compose logs -f sagecare-api frontend
```

Pour arrêter les services sans supprimer les données persistantes :

```powershell
docker compose down
```

### Création du premier administrateur

Après application des migrations, exécuter le script interactif suivant :

```powershell
docker compose run --rm sagecare-api python database/scripts/create_admin.py --email admin@example.com --first-name Admin --last-name SageCare
```

Le mot de passe est demandé sans être affiché. Remplacer l'adresse et les noms d'exemple par les informations souhaitées.

## Démarrage local hors Docker

### Backend

Depuis la racine, après avoir configuré `apps/backend/.env` et rendu PostgreSQL accessible :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r apps/backend/requirements-dev.txt
# Alembic lit DATABASE_URL à la racine. Vérifier la base cible avant la migration.
python -m alembic upgrade head
python -m uvicorn apps.backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

Dans un second terminal :

```powershell
Set-Location apps/frontend
corepack enable
pnpm install --frozen-lockfile
pnpm dev
```

Le serveur Vite écoute par défaut sur `http://localhost:5173` et communique avec l'API selon la configuration de `apps/frontend/.env`.

## Pipeline de données local

Installer d'abord les dépendances Python de la racine dans l'environnement virtuel :

```powershell
python -m pip install -r requirements-dev.txt
```

Le pipeline local exécute successivement :

1. le scraping Selenium, sauf demande contraire ;
2. la validation du CSV brut ;
3. le prétraitement du dataset RAG ;
4. la validation du dataset final ;
5. le découpage des articles ;
6. la validation des chunks ;
7. la construction et la validation de l'index ChromaDB ;
8. l'archivage du dataset final.

Lancement complet :

```powershell
python services/knowledge_pipeline/pipeline/run_pipeline.py
```

Traitement des données déjà collectées, sans accès au site :

```powershell
python services/knowledge_pipeline/pipeline/run_pipeline.py --skip-scraping
```

Validation et préparation sans reconstruire l'index :

```powershell
python services/knowledge_pipeline/pipeline/run_pipeline.py --skip-scraping --skip-indexing
```

Les bornes de pagination et le délai du scraper se règlent notamment avec `SAGE_START_PAGE`, `SAGE_END_PAGE` et `SAGE_REQUEST_DELAY`.

## Orchestration Airflow

La pile Airflow dispose de sa propre configuration Docker dans `services/airflow/`. Elle comprend le serveur web Airflow, le scheduler, le processeur de DAG, PostgreSQL, Selenium Chrome et les services SageCare nécessaires au pipeline.

Avant de démarrer Airflow, arrêter les services de la pile racine avec `docker compose stop` depuis la racine. Les deux configurations utilisent les mêmes ports et des volumes PostgreSQL distincts. Elles partagent uniquement l’index vectoriel. Construire d’abord l’image de l’API avec `docker compose build sagecare-api`.

Depuis le dossier `services/airflow/`, préparer la configuration :

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Renseigner les mots de passe PostgreSQL et administrateur dans ce fichier, puis générer deux clés indépendantes pour `AIRFLOW_JWT_SECRET` (64 octets minimum) et `JWT_SECRET_KEY`. Consulter le [guide Airflow](services/airflow/README.md) avant le premier lancement.

```powershell
docker volume create sagecare-vector-store-data
docker build --build-arg AIRFLOW_VERSION=3.3.0 -t projectstage-airflow:3.3.0 .
docker compose up --no-build airflow-init
docker compose up -d --no-build
docker compose ps
```

L'interface Airflow utilise le port défini par `AIRFLOW_WEB_PORT` dans `services/airflow/.env`. Le modèle fourni utilise `8082`. Le navigateur Selenium expose par défaut WebDriver sur `4444` et noVNC sur `7900`.

Le DAG manuel `sage_kb_pipeline` orchestre les tâches suivantes :

```text
collect_and_scrape
  -> validate_raw_data
  -> preprocess_data
  -> validate_final_dataset
  -> import et vérification PostgreSQL (optionnelles)
  -> chunk_articles
  -> validate_chunks
  -> build_vector_index
  -> validate_vector_index
  -> archive_dataset
```

Au déclenchement, les paramètres permettent notamment de choisir les pages, le délai, le mode sans interface graphique et l'omission du scraping, de l'import PostgreSQL ou de l'indexation. Le DAG est limité à une exécution simultanée et l'archivage intervient après les validations.

Pour suivre ou arrêter la pile :

```powershell
docker compose logs -f airflow-webserver airflow-scheduler
docker compose down
```

La pile Airflow et la pile racine utilisent certains noms de conteneurs et ports identiques. Avec les valeurs par défaut, arrêter une pile avant de démarrer l'autre afin d'éviter les conflits.

Pour plus de détails, consulter [services/airflow/README.md](services/airflow/README.md).

## Rôles et permissions

### Client

- crée et consulte ses tickets ;
- suit leur état et leur historique ;
- ajoute des pièces jointes selon les règles du ticket ;
- consulte les articles et utilise l'assistant RAG ;
- reçoit ses notifications.

### Technicien

- consulte les tickets accessibles et prend en charge un ticket non affecté ;
- met à jour la priorité, le statut et la résolution selon son affectation ;
- accède à l'historique, aux pièces jointes et à la base de connaissances.

### Administrateur

- consulte le tableau de bord et l'ensemble des tickets ;
- crée, active, désactive et administre les utilisateurs ;
- affecte ou réaffecte les tickets aux techniciens actifs ;
- accède aux fonctions de connaissance et de notification.

Les contrôles d'autorisation sont appliqués côté API ; l'interface adapte également les actions visibles au rôle connecté.

## Tests et contrôles qualité

### Python et backend

Installer les deux listes de dépendances avec `python -m pip install -r requirements-dev.txt -r apps/backend/requirements-dev.txt`. Les contrôles liés aux CSV sont ignorés si les données locales sont absentes. Réserver les tests d’intégration à une base de test dédiée.

```powershell
.\.venv\Scripts\python.exe -m pytest apps/backend/tests tests services/knowledge_pipeline/tests -q
```

### Frontend

```powershell
Set-Location apps/frontend
pnpm typecheck
pnpm test
pnpm build
```

### Validations ciblées du pipeline

```powershell
python services/knowledge_pipeline/validation/validate_raw_data.py
python services/knowledge_pipeline/validation/validate_final_dataset.py
python services/knowledge_pipeline/validation/validate_chunks.py
python services/knowledge_pipeline/validation/validate_vector_index.py
```

Ces commandes dépendent de la présence des fichiers produits par les étapes précédentes.

## Données et persistance

- `data/raw/` contient le CSV collecté par Selenium ;
- `data/processed/` contient le dataset RAG et les rejets de prétraitement ;
- `data/chunks/` contient les unités destinées à l'indexation ;
- `data/vector_store/chroma/` contient l'index vectoriel local ;
- `data/archives/` contient les copies horodatées du dataset final ;
- le volume Docker PostgreSQL conserve les données métier ;
- le volume des pièces jointes conserve les fichiers associés aux tickets.

Ne pas versionner les bases, index, journaux, secrets ou fichiers utilisateurs produits en exploitation.

Les datasets et index construits à partir de la Sage KnowledgeBase sont exclus de Git par défaut. Ne pas les ajouter de force à un dépôt public sans avoir vérifié les droits de reproduction et de redistribution applicables. Pour une démonstration publique, privilégier un petit échantillon dont la diffusion est explicitement autorisée.

## Limites actuelles

- le scraping dépend de la structure HTML et des conditions d'accès de la base de connaissances source ;
- les performances de recherche dépendent de la qualité du dataset, du découpage et du modèle d'embeddings ;
- l'utilisation d'un fournisseur de modèle de langage nécessite une clé valide et peut engendrer des coûts externes ;
- la configuration Docker fournie cible un environnement local de développement et doit être renforcée avant une exposition publique ;
- aucune licence de distribution n'est actuellement fournie dans le dépôt.

## Perspectives

- renforcer les métriques et alertes d'exploitation ;
- automatiser la rotation des secrets et les sauvegardes PostgreSQL ;
- enrichir l'évaluation de la recherche RAG ;
- ajouter une stratégie de déploiement pour les environnements de recette et de production ;
- améliorer la résilience du scraping face aux évolutions de la source.

## Documentation complémentaire

- [Backend](apps/backend/README.md)
- [Frontend](apps/frontend/README.md)
- [Airflow](services/airflow/README.md)
