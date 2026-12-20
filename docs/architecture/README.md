# Architecture de SageCare

Le frontend React utilise les routes `/api/v1`. Dans Docker, Nginx transmet ces requêtes à FastAPI. Les routes délèguent les opérations aux services métier, puis aux dépôts SQLAlchemy. PostgreSQL conserve les utilisateurs, tickets, messages et métadonnées. Un volume séparé conserve les pièces jointes.

Le [pipeline](../../services/knowledge_pipeline/README.md) transforme les articles en passages indexés. Airflow et l’API partagent le volume `sagecare-vector-store-data`. ChromaDB est embarqué dans les processus Python. L’assistant utilise les passages pertinents pour construire une réponse sourcée.

Voir les [instructions de démarrage](../../README.md) et la [configuration Airflow](../../services/airflow/README.md).
