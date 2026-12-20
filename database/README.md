# Persistance PostgreSQL SageCare

PostgreSQL conserve les articles Sage et les identités applicatives. SQLAlchemy 2.x décrit le schéma en Python, psycopg 3 assure la communication avec PostgreSQL et Alembic versionne les changements du schéma.

## Structure

- `base.py` : base déclarative SQLAlchemy.
- `session.py` : moteur et fabrique de sessions.
- `models/` : modèles persistants.
- `scripts/check_connection.py` : contrôle non destructif de la connexion.
- `scripts/create_admin.py` : création sécurisée et idempotente du premier administrateur.
- `migrations/` : historique Alembic versionné.

## Configuration

La variable obligatoire `DATABASE_URL` utilise le dialecte psycopg 3 :

```text
postgresql+psycopg://utilisateur:mot_de_passe@hote:port/base
```

Depuis Windows, PostgreSQL est accessible sur `localhost:5433`. Depuis un conteneur du même réseau Compose, utiliser `sagecare-postgres:5432`. Ne versionnez jamais le fichier `.env` réel.

## Commandes

```powershell
alembic upgrade head
alembic downgrade -1
python database/scripts/check_connection.py
```

Les tables doivent toujours être créées ou modifiées par Alembic, jamais manuellement dans pgAdmin. pgAdmin sert principalement à visualiser le schéma et à exécuter des requêtes de contrôle.

## Utilisateurs

La révision `8ed36f7f90b9` ajoute uniquement la table `users` et l’Enum PostgreSQL `user_role`. Les valeurs autorisées sont `client`, `technician` et `admin`. Les contraintes garantissent l’unicité de l’email normalisé et de l’UUID public ; l’index `ix_users_role` facilite les futurs filtres de permissions.

Le hash Argon2 est produit par le backend avant l’écriture. PostgreSQL ne reçoit jamais le mot de passe en clair. La création initiale se fait avec `scripts/create_admin.py`, jamais avec une route publique.

## Import du dataset RAG

`scripts/import_sage_articles.py` lit le fichier central défini par `shared.python.paths.RAG_DATASET_FILE`. Le CSV doit contenir `id`, `probleme`, `source_url` et `texte_rag`; les sept autres colonnes RAG sont facultatives.

La correspondance est directe, sauf `id` qui devient `article_uid`. Cette clé métier identifie durablement un article, tandis que `source_url` reste elle aussi unique. Un SHA-256, `content_hash`, couvre tous les champs fonctionnels afin de distinguer un article modifié d'un article identique.

L'UPSERT PostgreSQL applique les règles suivantes :

- nouvel `article_uid` : insertion ;
- hash différent : mise à jour ;
- hash identique : aucune écriture ;
- données obligatoires absentes ou conflit d'unicité : rejet expliqué.

```powershell
python database/scripts/import_sage_articles.py --dry-run --verbose
python database/scripts/import_sage_articles.py
python database/scripts/import_sage_articles.py --batch-size 50
python database/scripts/verify_sage_articles.py
```

Un second import du même fichier doit produire uniquement des articles `unchanged`. Chaque exécution génère dans `database/reports/` un rapport JSON sans secret contenant les compteurs, la durée, le hash du fichier et une liste limitée des rejets. Une erreur bloquante provoque un rollback de la transaction active et un code de sortie non nul.

Dans Airflow, l'import s'exécute après `validate_final_dataset` et avant le chunking. Compose injecte une `DATABASE_URL` utilisant `sagecare-postgres:5432`; `localhost:5433` reste réservé aux commandes lancées depuis Windows. Le DAG vérifie la connexion et la table avant l'import, mais n'exécute jamais automatiquement `alembic upgrade head`.
