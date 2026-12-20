# Pipeline de connaissance Sage

Ce service transforme les articles Sage KnowledgeBase en données exploitables
par l'assistant RAG SageCare.

## Composants

- `scraping/` : collecte Selenium résiliente des articles ;
- `validation/` : contrôles des datasets, chunks et index ;
- `preprocessing/` : normalisation du CSV brut en dataset RAG ;
- `chunking/` : découpage déterministe des articles ;
- `embeddings/` : construction et interrogation de l'index ChromaDB ;
- `pipeline/` : orchestration locale et archivage.

Les données restent sous `data/` à la racine du projet. Le chemin canonique est
fourni par `shared.python.paths` et peut être surchargé avec `SAGE_PROJECT_ROOT`.

## Exécution locale

Depuis la racine du projet :

```powershell
python services/knowledge_pipeline/pipeline/run_pipeline.py
```

Sans scraping ni reconstruction de l'index :

```powershell
python services/knowledge_pipeline/pipeline/run_pipeline.py --skip-scraping --skip-indexing
```

Validations ciblées :

```powershell
python services/knowledge_pipeline/validation/validate_raw_data.py
python services/knowledge_pipeline/validation/validate_final_dataset.py
python services/knowledge_pipeline/validation/validate_chunks.py
python services/knowledge_pipeline/validation/validate_vector_index.py
```

## Tests hors ligne

Les tests propres au pipeline sont regroupés avec le service :

```powershell
python -m pytest services/knowledge_pipeline/tests -q
```

Les contrôles transverses de structure et du DAG restent sous `tests/` à la
racine du dépôt.

Airflow exécute les mêmes scripts depuis `/opt/airflow/project` et transmet
`SAGE_PROJECT_ROOT=/opt/airflow/project`.
