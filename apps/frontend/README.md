# Frontend SageCare

Interface web React et TypeScript de la plateforme SageCare.

Le frontend couvre l'authentification, les espaces client, technicien et administrateur, la gestion des tickets, les notifications, la consultation de la base de connaissances et l'assistant RAG. Toutes les données métier et les réponses RAG proviennent de l'API FastAPI ; aucune clé de fournisseur LLM ne doit être placée dans les variables Vite.

## Prérequis

- Node.js 22 ;
- pnpm 10.

## Configuration

Depuis le dossier `apps/frontend/` :

```powershell
Copy-Item .env.example .env
```

Variables disponibles :

- `VITE_API_URL` : URL de l'API, vide lorsque le proxy Docker de même origine est utilisé ;
- `VITE_API_PREFIX` : préfixe des routes, `/api/v1` par défaut ;
- `VITE_API_TIMEOUT_MS` : délai maximal standard ;
- `VITE_RAG_TIMEOUT_MS` : délai maximal des requêtes RAG.

## Installation et démarrage

```powershell
corepack enable
pnpm install --frozen-lockfile
pnpm dev
```

Le serveur de développement est accessible par défaut sur `http://localhost:5173`.

## Contrôles

```powershell
pnpm typecheck
pnpm test
pnpm build
```

Le projet utilise exclusivement pnpm. Ne pas créer de `package-lock.json` ou de `yarn.lock`.
