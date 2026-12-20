# Installation de SageCare sous Windows

## Prérequis

- Windows 64 bits ;
- Node.js 22 ;
- pnpm 10 ;
- PowerShell.

## Installation

Depuis la racine du projet :

```powershell
Set-Location apps/frontend
corepack enable
$env:CI="true"
pnpm install --frozen-lockfile
pnpm typecheck
pnpm test
pnpm build
pnpm dev
```

Vite affiche normalement `http://localhost:5173/`.

Le projet utilise exclusivement pnpm. Ne pas lancer `npm install` ou `yarn` et ne pas créer de `package-lock.json`.

## Diagnostic de plateforme

En cas d'erreur liée aux dépendances natives :

```powershell
npm config get os
npm config get cpu
Get-ChildItem Env:npm_config_os,Env:npm_config_cpu -ErrorAction SilentlyContinue
```

Les deux premières commandes doivent afficher `null` et aucune variable d'environnement ne doit forcer une plateforme différente de Windows x64.
