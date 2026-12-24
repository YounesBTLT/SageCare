\set ON_ERROR_STOP on
BEGIN;
\copy public.sage_articles(article_uid,probleme,produit,cause_probable,solution,etapes_resolution,mots_cles,question_possible,type_document,source_url,texte_rag,content_hash,source_updated_at,created_at,updated_at,id) FROM '/tmp/sage_articles_rag.csv' WITH (FORMAT csv, HEADER, ENCODING 'UTF8')
SELECT setval(pg_get_serial_sequence('public.sage_articles','id'), max(id)) FROM public.sage_articles;
COMMIT;
