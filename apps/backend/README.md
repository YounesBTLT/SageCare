# Backend FastAPI SageCare

API FastAPI de SageCare : consultation des articles et authentification JWT.

L’assistant RAG authentifié réutilise l’index Chroma canonique et le modèle
d’embedding multilingue 384 dimensions. Il expose `POST /api/v1/rag/query` et
reste désactivé tant que le fournisseur LLM n’est pas configuré. Voir
[la documentation RAG](../docs/RAG_BACKEND_FRONTEND_INTEGRATION.md).
La configuration du fournisseur Gemini avec le SDK officiel `google-genai` est
décrite dans [docs/GEMINI_CONFIGURATION.md](../docs/GEMINI_CONFIGURATION.md).

La première gestion complète des tickets est documentée dans
[docs/TICKETS.md](../docs/TICKETS.md). Elle comprend création client, visibilité
par rôle, affectation, transitions, priorité, résolution, fermeture, pagination
et filtres, sans suppression physique.

Les conversations, notes internes et la piste d'audit sont documentées dans
[docs/TICKET_MESSAGES_AND_HISTORY.md](../docs/TICKET_MESSAGES_AND_HISTORY.md).
Chaque action importante et son événement d'audit partagent une transaction
unique. Les notes internes sont filtrées côté serveur et ne sont jamais envoyées
aux clients.

Les uploads sécurisés et le stockage persistant sont documentés dans
[docs/TICKET_ATTACHMENTS.md](../docs/TICKET_ATTACHMENTS.md). Les binaires sont
conservés dans le volume Docker `sagecare_attachments_data`; PostgreSQL ne stocke
que les métadonnées. Les chemins sont générés par UUID, la taille est contrôlée
pendant l'écriture et les fichiers internes sont filtrés côté serveur.

## État de cette première tranche

Fonctionnalités disponibles :

- configuration validée par variables d’environnement ;
- réutilisation de SQLAlchemy 2.x, psycopg 3 et du modèle `database.models.SageArticle` ;
- santé de l’API et de PostgreSQL ;
- liste paginée et filtrée des articles ;
- lecture par `article_uid` ;
- recherche textuelle PostgreSQL avec `ILIKE` ;
- documentation Swagger/ReDoc ;
- tests API isolés et test d’intégration PostgreSQL optionnel.

L'authentification comprend login, access/refresh JWT, rotation, révocation,
logout global, profil courant et contrôle de rôles. Voir
[la documentation d'authentification](../docs/AUTHENTICATION.md). Les tickets,
MFA, récupération de mot de passe et connexion frontend complète restent hors périmètre.

## Structure

```text
apps/backend/
├── app/
│   ├── api/                 # dépendances et routes HTTP v1
│   ├── core/                # configuration, erreurs et logging
│   ├── repositories/        # requêtes SQLAlchemy 2.x
│   ├── schemas/             # contrats Pydantic publics
│   ├── services/            # logique applicative
│   └── main.py              # application ASGI
├── tests/                   # tests unitaires/API et intégration optionnelle
├── .env.example
├── Dockerfile
├── requirements-dev.txt
├── requirements.txt
└── pytest.ini
```

Les modèles ne sont pas dupliqués dans le backend. L’API importe :

- `database.session.SessionLocal` ;
- `database.session.engine` via la couche existante ;
- `database.models.SageArticle`.

Alembic continue d’utiliser `database.base.Base`. L’API n’exécute ni `create_all()`, ni migration au démarrage.

## Règle de modification des rôles

Un administrateur peut créer un nouveau compte avec l'un des trois rôles. Pour
un compte existant, la modification est limitée à `technician` et `admin`. La
destination `client` est refusée par l'interface et par le backend avec HTTP
`409` et le code `CLIENT_ROLE_ASSIGNMENT_FORBIDDEN`. Les protections du dernier
administrateur actif, du propre rôle de l'administrateur et des tickets actifs
d'un technicien restent appliquées.

## Configuration

Copier l’exemple, puis remplacer uniquement les valeurs fictives dans le fichier non versionné :

```powershell
Copy-Item apps\backend\.env.example apps\backend\.env
```

Variables principales :

| Variable | Rôle | Exemple de développement |
|---|---|---|
| `APP_NAME` | titre OpenAPI | `SageCare API` |
| `APP_VERSION` | version exposée | `0.1.0` |
| `API_V1_PREFIX` | préfixe des routes | `/api/v1` |
| `ENVIRONMENT` | nom de l’environnement | `development` |
| `DEBUG` | mode debug FastAPI | `true` localement |
| `DATABASE_URL` | connexion SQLAlchemy obligatoire | voir ci-dessous |
| `CORS_ORIGINS` | origines frontend autorisées | `http://localhost:5173` |
| `PASSWORD_MIN_LENGTH` | longueur minimale des mots de passe | `10` |
| `JWT_SECRET_KEY` | secret de signature, 32 caractères minimum | non versionné |
| `JWT_ALGORITHM` | algorithme autorisé | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | durée access token | `15` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | durée refresh token | `7` |
| `JWT_ISSUER` / `JWT_AUDIENCE` | contexte JWT | `sagecare-api` / `sagecare-users` |

Depuis Windows, PostgreSQL est joint par le port publié :

```text
postgresql+psycopg://sagecare_user:<mot_de_passe>@localhost:5433/sagecare_db
```

Depuis un futur conteneur du réseau Compose, le nom du service et le port interne sont utilisés :

```text
postgresql+psycopg://sagecare_user:<mot_de_passe>@sagecare-postgres:5432/sagecare_db
```

Dans un conteneur, `localhost` désigne le conteneur lui-même. Aucun mot de passe réel ne doit être placé dans Python ou versionné. `.env`, `apps/backend/.env` et `services/airflow/.env` sont ignorés par Git.

## Installation PowerShell

Depuis la racine du projet :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r apps\backend\requirements-dev.txt
```

## Lancement

Toujours depuis la racine :

```powershell
uvicorn apps.backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

Adresses utiles :

- santé : <http://localhost:8000/health> ;
- Swagger : <http://localhost:8000/docs> ;
- ReDoc : <http://localhost:8000/redoc> ;
- schéma OpenAPI : <http://localhost:8000/openapi.json>.

## Routes

| Méthode | Route | Description |
|---|---|---|
| GET | `/health` | santé du processus, sans PostgreSQL |
| GET | `/api/v1/health` | même contrat sous le routeur v1 |
| GET | `/api/v1/health/database` | `SELECT 1`, base et utilisateur courant |
| GET | `/api/v1/sage-articles` | liste paginée et filtrée |
| GET | `/api/v1/sage-articles/search?q=index` | recherche textuelle PostgreSQL |
| GET | `/api/v1/sage-articles/{article_uid}` | détail d’un article |
| POST | `/api/v1/auth/login` | connexion email/mot de passe |
| POST | `/api/v1/auth/refresh` | rotation des tokens |
| POST | `/api/v1/auth/logout` | révocation d'une session |
| POST | `/api/v1/auth/logout-all` | révocation de toutes les sessions |
| GET | `/api/v1/users/me` | profil authentifié |

Paramètres de liste : `page` (défaut 1), `page_size` (défaut 20, maximum 100), `produit`, `type_document` et `search`.

La recherche porte sur `probleme`, `solution`, `cause_probable`, `produit` et `mots_cles`. Elle n’utilise pas ChromaDB dans cette tranche.

Les réponses publiques n’exposent ni l’identifiant numérique interne, ni `content_hash`, ni la configuration de connexion.

## Utilisateurs et rôles

La table `users` est créée par la migration Alembic `8ed36f7f90b9_create_users_table.py`. Elle conserve :

- identité : UUID public, email normalisé, prénom et nom ;
- authentification future : uniquement `password_hash` ;
- rôle fixe : `client`, `technician` ou `admin` ;
- statut : actif et vérifié ;
- suivi : dernière connexion, création et mise à jour.

Les rôles utilisent l’Enum PostgreSQL `user_role`. L’email et l’UUID public sont uniques. Les emails sont normalisés en minuscules par le service avant écriture.

Le mot de passe doit contenir au moins 10 caractères, une lettre et un chiffre, avec un maximum de 128 caractères. Il est transformé avec Argon2 via `pwdlib` :

```text
mot de passe saisi → validation → Argon2 → password_hash → PostgreSQL
```

Le mot de passe et son hash ne sont jamais retournés par les schémas publics.

### Migration

Depuis la racine, avec une `DATABASE_URL` locale valide :

```powershell
python -m alembic current
python -m alembic upgrade head
python -m alembic history
```

Les migrations ne sont pas exécutées automatiquement au démarrage de l’API.
La révision `c18869aa5178` ajoute uniquement la table `refresh_tokens`.

### Création du premier administrateur

Commande locale interactive, avec une adresse réellement valide :

```powershell
python database\scripts\create_admin.py `
  --email admin@example.com `
  --first-name Admin `
  --last-name SageCare
```

Le script demande et confirme le mot de passe avec `getpass`. Dans un environnement automatisé local, `INITIAL_ADMIN_PASSWORD` peut être injectée temporairement dans le processus ; elle ne doit jamais être versionnée ou affichée.

Dans Docker :

```powershell
Set-Location services/airflow
docker compose run --rm sagecare-api `
  python database/scripts/create_admin.py `
  --email admin@example.com `
  --first-name Admin `
  --last-name SageCare
```

Une seconde exécution avec le même email est refusée proprement. Aucune route
`POST /users`, inscription ou création d’administrateur n’est exposée.
`GET /api/v1/users/me` expose uniquement le profil de l'utilisateur authentifié.

## Tests

Tests isolés, sans accès à PostgreSQL :

```powershell
pytest apps\backend\tests -v
```

Le test réel de `/api/v1/health/database` est marqué `integration` et ignoré par défaut. Pour le lancer avec une `DATABASE_URL` valide :

```powershell
$env:SAGECARE_RUN_DB_TESTS="1"
pytest apps\backend\tests -v -m integration
```

Les tests de cette tranche ne modifient pas `sage_articles`.

Vérification syntaxique :

```powershell
python -m compileall backend
```

## Docker

### Architecture

```text
Windows
  → http://localhost:8000
  → conteneur sagecare-api:8000
  → sagecare-postgres:5432
  → base sagecare_db dans le volume sagecare_postgres_data
```

L’image utilise Python 3.12 slim, un utilisateur non privilégié et uniquement les dépendances nécessaires à l’API. Le Compose fournit des contextes BuildKit ciblés pour `apps/backend/app`, `database/` et `shared/python/`. Cette méthode conserve les imports sous `/app` sans envoyer les datasets, index ChromaDB, tests, logs, caches, secrets ou historique Git au daemon Docker. Les dépendances runtime canoniques sont dans `apps/backend/docker-context/requirements.txt` et restent accessibles localement par `apps/backend/requirements.txt`.

Le Compose utilise son réseau par défaut. Le DNS Docker permet donc à l’API de joindre `sagecare-postgres:5432`. Le port `localhost:5433` reste réservé aux processus lancés directement depuis Windows.

### Construction et démarrage

Depuis `services/airflow/` :

```powershell
docker compose build sagecare-api
docker compose up -d sagecare-postgres sagecare-api
docker compose ps
```

L’API attend le healthcheck de PostgreSQL. Son propre healthcheck appelle `/health`, qui vérifie le processus FastAPI sans dépendre de PostgreSQL.

Logs sans afficher la configuration complète :

```powershell
docker compose logs --tail 200 sagecare-api
```

Arrêt et redémarrage sans supprimer le volume :

```powershell
docker compose stop sagecare-api
docker compose start sagecare-api
docker compose restart sagecare-api
```

Ne pas utiliser `docker compose down -v` : cette commande supprimerait les volumes si elle était exécutée avec les options correspondantes.

### Vérifications dans le conteneur

```powershell
docker compose exec sagecare-api python -c "import apps.backend.app.main; print('import ok')"
docker compose exec sagecare-api python -c "from database.session import engine; print(engine.url.render_as_string(hide_password=True))"
```

La seconde commande doit afficher l’hôte `sagecare-postgres:5432` et masquer le mot de passe.

Les tests ne sont volontairement pas installés dans l’image runtime. Ils s’exécutent localement avec `apps/backend/requirements-dev.txt`. Une cible Docker de test pourra être ajoutée lorsque le projet disposera d’une base dédiée aux tests.

### CORS

`CORS_ORIGINS` accepte une liste séparée par des virgules ou une liste JSON. La valeur de développement autorise `http://localhost:5173`. Ne pas utiliser `*` en production.

### Migrations

Le conteneur ne lance ni `create_all()`, ni `alembic upgrade head` automatiquement.
Lancer explicitement `docker compose run --rm sagecare-api alembic upgrade head`.
Cette migration ne modifie pas `sage_articles`.

### Problèmes fréquents

- **Port 8000 occupé** : changer `SAGECARE_API_PORT` dans `services/airflow/.env` ou libérer le processus concerné.
- **PostgreSQL non healthy** : vérifier `docker compose ps` et les logs de `sagecare-postgres`.
- **Mot de passe incorrect** : aligner `SAGECARE_POSTGRES_PASSWORD` avec le volume existant ; changer la variable ne change pas automatiquement le mot de passe déjà initialisé dans PostgreSQL.
- **`DATABASE_URL` absente** : vérifier les variables du service avec `docker compose config`, sans partager sa sortie si elle contient des secrets.
- **Import Python impossible** : confirmer `PYTHONPATH=/app` et reconstruire l’image depuis la racine prévue.
- **Table absente** : vérifier l’état Alembic avant toute migration ; ne pas utiliser `create_all()`.
- **Requirements modifiés** : relancer `docker compose build sagecare-api`.
- **Healthcheck en échec** : consulter les logs API et tester `/health` depuis le conteneur.
- **DNS Docker incorrect** : les services doivent appartenir au même projet Compose/réseau.

## Vérification manuelle

Après démarrage, tester dans Swagger ou dans le navigateur :

```text
GET /health
GET /api/v1/health/database
GET /api/v1/sage-articles?page=1&page_size=10
GET /api/v1/sage-articles/{article_uid}
GET /api/v1/sage-articles/search?q=index
```

## Prochaines étapes

1. créer les modèles de tickets, statuts et priorités ;
2. créer leurs migrations ;
3. appliquer les permissions client, technicien et admin ;
4. créer les premières routes de gestion des tickets.
# Notifications internes

SageCare persiste les notifications importantes des tickets dans PostgreSQL : création, affectation, messages, notes internes (support uniquement), changements de statut, pièces jointes et priorité critique. Les routes protégées `/api/v1/notifications` fournissent liste, compte non lu, lecture et archivage logique. Chaque compte voit exclusivement ses propres notifications. Voir `docs/NOTIFICATIONS.md` pour les déclencheurs, permissions, tests et limites (pas encore d’email, push ou temps réel).
