# Diagnostic local

Depuis la racine, lancer `docker compose ps` puis `docker compose logs --tail 50 sagecare-api frontend`.

| Symptôme | Vérification |
|---|---|
| Port occupé | Contrôler les ports publiés avec `docker ps`. Les deux piles Compose partagent 5433 et 8000 par défaut. |
| Volume externe absent | Créer `sagecare-vector-store-data` avant le premier démarrage. |
| API inaccessible | Vérifier `/health` sur le port 8000 et les migrations Alembic. |
| Assistant indisponible | Consulter `/api/v1/health/rag`, puis vérifier la collection, le modèle et la configuration du fournisseur. |

Conserver les volumes existants et retirer les secrets des journaux avant tout partage.
