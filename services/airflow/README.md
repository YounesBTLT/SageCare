# Airflow local — pipeline Sage KnowledgeBase

Cette infrastructure lance depuis l'interface Airflow le pipeline complet : collecte Selenium, validations, preprocessing, chunking, embeddings Sentence Transformers, index ChromaDB et archivage.

## Stockage de l'index vectoriel

Airflow et l'API partagent le volume Docker Linux externe
`sagecare-vector-store-data`. Il évite les verrous SQLite d'un bind mount
Windows pendant le remplacement atomique de `chroma`.

À la première installation, créer le volume avant `docker compose up` :

```powershell
docker volume create sagecare-vector-store-data
```

Si un index existe déjà dans `data/vector_store/chroma`, le copier dans ce
volume avant le premier démarrage. Ne supprimez pas ce volume pour relancer
Airflow. Ses dossiers utilisent le groupe `0` partagé par Airflow (`50000:0`)
et l'API (`10001:0`), avec le mode `2775`.

Après une reconstruction, redémarrer l'API pour qu'elle libère son ancien
client Chroma en mémoire et ouvre immédiatement l'index publié :

```powershell
docker restart sagecare-api
```

## Architecture

- `airflow-webserver` exécute l'API server et sert l'interface Airflow 3 ;
- `airflow-scheduler` exécute les tâches avec `LocalExecutor` ;
- `airflow-dag-processor` analyse les DAGs ;
- `postgres` conserve les métadonnées Airflow dans un volume nommé ;
- `selenium-chrome` fournit Chrome Remote avec 2 Go de `/dev/shm` ;
- ChromaDB utilise `PersistentClient` dans le projet, sans service Chroma séparé.

Airflow 3 exécute les tâches via son Execution API interne. Le scheduler utilise
`http://airflow-webserver:8080/execution/` et partage avec l'API server la clé
`AIRFLOW_JWT_SECRET` définie uniquement dans `.env`. Cette clé doit contenir au
moins 64 octets aléatoires et ne doit jamais être committée.

Le projet est monté sous `/opt/airflow/project`. Les chemins de données sont donc :

```text
/opt/airflow/project/data/raw
/opt/airflow/project/data/processed
/opt/airflow/project/data/vector_store
/opt/airflow/project/data/archives
```

Le montage unique `../../:/opt/airflow/project` expose le projet entier, y compris
`data`, et rend les résultats immédiatement visibles sur l'hôte. Compose
définit `SAGE_PROJECT_ROOT=/opt/airflow/project` et
`PYTHONPATH=/opt/airflow/project`; aucun second montage ne masque `data`.

## Prérequis et préparation PowerShell

Prérequis : Docker Desktop avec Compose v2, au moins 8 Go de RAM disponibles et suffisamment d'espace pour l'image Python, PyTorch et le modèle d'environ 470 Mo.

Depuis la racine du projet :

```powershell
Copy-Item services/airflow/.env.example services/airflow/.env
New-Item -ItemType Directory -Force services/airflow/logs, services/airflow/dags, data/raw, data/processed, data/vector_store, data/archives | Out-Null
notepad services/airflow/.env
```

Remplacer les deux mots de passe `CHANGE_ME`. Adapter `AIRFLOW_WEB_PORT`, `SELENIUM_PORT` ou `SELENIUM_NOVNC_PORT` si un port est occupé.

## Construction et initialisation

Le conflit initial provenait du bloc `build` placé dans l'ancre commune : les quatre services Airflow tentaient d'exporter simultanément la même image. Compose référence désormais uniquement `projectstage-airflow:3.3.0`. L'image personnalisée se construit explicitement une seule fois :

```powershell
Set-Location services/airflow
docker build --build-arg AIRFLOW_VERSION=3.3.0 -t projectstage-airflow:3.3.0 .
docker compose up --no-build airflow-init
docker compose ps -a
```

`airflow-init` doit terminer avec `Exited (0)`. Le Dockerfile installe d'abord `torch` depuis l'index officiel CPU de PyTorch, puis Sentence Transformers et ChromaDB. Cela évite CUDA et les paquets NVIDIA ; `torch.version.cuda` doit être `None`.

Si l'image existe déjà, la valider avant toute reconstruction :

```powershell
docker image inspect projectstage-airflow:3.3.0
docker run --rm projectstage-airflow:3.3.0 python -c "import airflow, pandas, selenium, chromadb, sentence_transformers, torch; print('IMPORTS_OK', airflow.__version__, torch.__version__, torch.version.cuda)"
```

Si `IMPORTS_OK` est affiché avec Airflow 3.3.0 et une version `+cpu`, conserver l'image et exécuter directement l'initialisation avec `--no-build`.

## Démarrage et arrêt

```powershell
Set-Location services/airflow
docker compose up -d --no-build
docker compose ps
```

Interface détectée : `http://localhost:8082`. Le port 8080 était occupé par un autre conteneur et `AIRFLOW_WEB_PORT` a donc été fixé à 8082.

L'infrastructure utilise explicitement le `FabAuthManager`. Le compte administrateur est créé par `airflow-init` à partir de `AIRFLOW_ADMIN_USERNAME` et `AIRFLOW_ADMIN_PASSWORD` définis dans `services/airflow/.env`; aucune valeur sensible n'est écrite dans le fichier Compose. Lors de la première initialisation, exécuter :

```powershell
Set-Location services/airflow
docker compose up --no-build airflow-init
docker compose up -d --no-build --force-recreate airflow-webserver airflow-scheduler airflow-dag-processor
```

Vérifier le gestionnaire et le compte sans afficher de mot de passe :

```powershell
docker compose exec airflow-webserver airflow config get-value core auth_manager
docker compose exec airflow-webserver airflow users list
```

Pour changer le mot de passe d'un compte existant, utiliser la commande FAB interactive suivante. Elle demande le nouveau mot de passe sans l'inscrire dans le fichier Compose ou la documentation :

```powershell
docker compose exec airflow-webserver airflow users reset-password --username admin
```

Les variables `AIRFLOW_DB_USER` et `AIRFLOW_DB_PASSWORD` authentifient les services auprès de PostgreSQL. Elles ne permettent pas de se connecter à l'interface. `AIRFLOW_ADMIN_USERNAME` et `AIRFLOW_ADMIN_PASSWORD` servent uniquement à créer le compte Airflow lors de l'initialisation.

En cas de `401 Unauthorized` : vérifier d'abord le gestionnaire et le compte avec les deux commandes ci-dessus, consulter `docker compose logs --tail 300 airflow-init airflow-webserver`, puis réinitialiser le mot de passe avec la commande interactive si le compte existe. Ne jamais supprimer le volume PostgreSQL pour corriger un simple problème d'identifiants et ne jamais rechercher ou recopier un mot de passe généré dans les logs.

Arrêt sans supprimer les données :

```powershell
docker compose --env-file services/airflow/.env -f services/airflow/docker-compose.yml down
```

Ne pas utiliser `down -v` sauf réinitialisation volontaire de PostgreSQL et du cache modèle.

## DAG et paramètres manuels

Dans l'interface, ouvrir `sage_kb_pipeline`, cliquer sur **Trigger DAG**, renseigner les paramètres puis confirmer.

Ordre des tâches :

```text
collect_and_scrape
→ validate_raw_data
→ preprocess_data
→ validate_final_dataset
→ chunk_articles
→ validate_chunks
→ build_vector_index
→ validate_vector_index
→ archive_dataset
```

Paramètres :

- `start_page` : 1 par défaut ;
- `end_page` : 2 ;
- `request_delay` : 2 secondes ;
- `headless` : `true` ;
- `skip_scraping` : `collect_and_scrape` termine en succès sans ouvrir Selenium et poursuit avec le CSV brut existant ;
- `skip_indexing` : réutilise l'index et le manifeste existants, puis exécute normalement `validate_vector_index`. La tâche échoue clairement si l'un des deux est absent ;
- `embedding_model` : `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` ;
- `embedding_batch_size` : 32 ;
- `chroma_collection` : `sage_kb_chunks`.

Le DAG est manuel, `catchup=False` et `max_active_runs=1`. Le scraping a deux retries espacés de deux minutes ; les validations et l'indexation ne sont pas relancées automatiquement.

## Premier test recommandé sans scraping

Déclencher avec :

```json
{
  "start_page": 1,
  "end_page": 1,
  "request_delay": 2,
  "headless": true,
  "skip_scraping": true,
  "skip_indexing": false,
  "embedding_model": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
  "embedding_batch_size": 32,
  "chroma_collection": "sage_kb_chunks"
}
```

Ce lancement réutilise `data/raw/sage_articles_extraits.csv`, reconstruit le dataset final, les chunks, l'index et les archives. Le premier chargement télécharge le modèle ; les suivants utilisent le volume `airflow-huggingface-cache` monté sous `/opt/airflow/.cache/huggingface` via `HF_HOME`.

Second test avec Selenium : conserver les mêmes valeurs, définir `skip_scraping=false` et limiter `start_page=end_page=1`.

Les booléens acceptent les valeurs JSON (`true`/`false`) et les chaînes usuelles
(`1`, `true`, `yes`, `on`). Le DAG utilise `all_success` sur sa chaîne linéaire :
un skip configuré est donc un retour réussi, pas une `AirflowSkipException`.

## Logs et contrôles

Les logs d'une tâche sont accessibles dans **Grid/Graph → tâche → Logs**. Les scripts écrivent directement dans stdout/stderr et les codes non nuls sont remontés à Airflow.

Logs des services :

```powershell
docker compose --env-file services/airflow/.env -f services/airflow/docker-compose.yml logs -f airflow-webserver airflow-scheduler airflow-dag-processor
docker compose --env-file services/airflow/.env -f services/airflow/docker-compose.yml logs selenium-chrome
```

Vérification Selenium depuis l'hôte et le scheduler :

```powershell
Invoke-RestMethod http://localhost:4444/status
docker compose --env-file services/airflow/.env -f services/airflow/docker-compose.yml exec airflow-scheduler python -c "import urllib.request; print(urllib.request.urlopen('http://selenium-chrome:4444/status').read().decode())"
```

La réponse doit contenir `ready: true`. noVNC est accessible sur `http://localhost:7900`; le scraper reste headless par défaut.

Vérification du DAG et des imports :

```powershell
docker compose --env-file services/airflow/.env -f services/airflow/docker-compose.yml exec airflow-dag-processor airflow dags list
docker compose --env-file services/airflow/.env -f services/airflow/docker-compose.yml exec airflow-dag-processor airflow dags list-import-errors
```

Vérification de Chroma et du manifeste :

```powershell
docker compose --env-file services/airflow/.env -f services/airflow/docker-compose.yml exec airflow-scheduler python /opt/airflow/project/services/knowledge_pipeline/validation/validate_vector_index.py
docker compose --env-file services/airflow/.env -f services/airflow/docker-compose.yml exec airflow-scheduler python -c "from pathlib import Path; print(Path('/opt/airflow/project/data/vector_store/index_manifest.json').read_text())"
```

## Erreurs fréquentes

- Modèle retéléchargé : vérifier le volume `airflow-huggingface-cache` et `HF_HOME`.
- `Permission denied` dans `data` : vérifier `AIRFLOW_UID` et les droits du dossier hôte.
- Selenium non joignable : utiliser le nom interne `selenium-chrome`, jamais `localhost`, depuis Airflow.
- Port occupé : modifier uniquement le port hôte dans `services/airflow/.env`.
- Import DAG en erreur : reconstruire l'image après toute modification de `services/airflow/requirements.txt`.
- Tâche bloquée à `Pre Execute` puis `up_for_retry` : vérifier
  `AIRFLOW__CORE__EXECUTION_API_SERVER_URL` et que `AIRFLOW_JWT_SECRET` est
  identique dans le scheduler et l'API server. Un `Connection refused` indique
  une URL interne absente ou incorrecte ; `Invalid auth token` indique des clés
  JWT différentes.
- `collect_and_scrape` échoue avec « sans créer le fichier brut attendu » :
  vérifier le texte visible de la page Sage et rechercher le fichier avec
  `find /opt/airflow -name sage_articles_extraits.csv -type f -print`. La tâche
  ne produit volontairement pas un CSV vide lorsque le portail renvoie zéro
  résultat.
- Cache Hugging Face non inscriptible : corriger uniquement le propriétaire du
  volume, sans le supprimer :

  ```powershell
  docker compose run --rm --no-deps --user 0:0 --entrypoint sh airflow-init -c "chown -R 50000:0 /opt/airflow/.cache/huggingface && chmod -R u+rwX,g+rwX,o-rwx /opt/airflow/.cache/huggingface"
  ```

- Run encore actif ou en retry : attendre son état terminal pour conserver son
  historique. Pour empêcher de nouveaux départs pendant un diagnostic, mettre
  temporairement le DAG en pause depuis l'interface ; ne pas supprimer la base
  ni les logs.
- Index incohérent : relancer avec `skip_indexing=false`; la reconstruction temporaire préserve l'ancien index tant que le nouveau n'est pas validé.
- Manque de mémoire pendant les embeddings : réduire `embedding_batch_size` à 8 ou 16.

Le dossier Chroma n'est pas copié dans les archives par défaut. Le manifeste est toujours archivé après validation réussie.

## Intégration PostgreSQL SageCare

Après `validate_final_dataset`, le DAG route l'exécution selon `skip_postgres` (défaut `false`). En fonctionnement normal, il lance `import_sage_articles_to_postgres`, puis `verify_sage_articles`, avant `chunk_articles`. Avec `skip_postgres=true`, les deux tâches PostgreSQL sont marquées `skipped` et le chunking continue. Une vraie erreur de connexion ou de qualité bloque en revanche toutes les étapes RAG suivantes.

```text
collect_and_scrape
→ validate_raw_data
→ preprocess_data
→ validate_final_dataset
→ route_postgres
→ import_sage_articles_to_postgres
→ verify_sage_articles
→ chunk_articles
→ validate_chunks
→ build_vector_index
→ validate_vector_index
→ archive_dataset
```

Depuis Windows, PostgreSQL SageCare est accessible par `localhost:5433`. Depuis Airflow, `localhost` désignerait le conteneur lui-même : Compose injecte donc `DATABASE_URL` avec l'hôte `sagecare-postgres:5432`, à partir des variables `SAGECARE_POSTGRES_*` conservées dans `services/airflow/.env`.

La migration doit être appliquée une fois avant les DAG Runs :

```powershell
alembic upgrade head
```

Le DAG ne lance aucune migration automatiquement. Il exécute un contrôle de connexion et exige que `sage_articles` existe avant l'import.

Test recommandé : `{"skip_scraping": true, "skip_indexing": true, "skip_postgres": false}`.

```powershell
docker compose exec airflow-scheduler python /opt/airflow/project/database/scripts/check_connection.py
docker compose exec airflow-scheduler python /opt/airflow/project/database/scripts/import_sage_articles.py --dry-run
docker compose exec airflow-scheduler python /opt/airflow/project/database/scripts/verify_sage_articles.py
```

## Vérification de l'environnement démarré

```powershell
Set-Location services/airflow
docker compose config
docker compose ps -a
docker compose logs --tail 200 airflow-webserver
docker exec airflow-airflow-dag-processor-1 airflow dags list
docker exec airflow-airflow-dag-processor-1 airflow dags list-import-errors
```

Le résultat attendu est : PostgreSQL, scheduler, webserver et Selenium healthy ; DAG processor `Up` ; `airflow-init` en `Exited (0)` ; `sage_kb_pipeline` présent et aucune erreur d'import. Ne pas utiliser `docker compose build` pour démarrer les services : après la construction explicite unique, toujours utiliser `--no-build`.
