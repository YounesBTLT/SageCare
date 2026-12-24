# SageCare — soutenance

Depuis la racine du projet, utiliser Python avec python-pptx, Pillow et PyMuPDF, puis PowerPoint sous Windows.

1. Exécuter `python presentation/scripts/deck.py` pour reconstruire les 33 diapositives et leurs notes à partir des images incluses.
2. Exécuter `./presentation/scripts/export.ps1` pour produire le PDF et contrôler les dimensions du texte dans PowerPoint.
3. Exécuter `python presentation/scripts/check.py presentation/SageCare-Soutenance.pdf presentation/all.jpg` pour vérifier le rendu. La planche reference.jpg présente le modèle initial.

## Ressources

Les fichiers .puml sont modifiables. Après édition, utiliser Java avec PlantUML pour exporter les diagrammes en SVG et PNG à 180 dpi. Le script prepare.py rétablit les sources UML initiales et les exporte avec le JAR du projet. Ne pas le relancer après une modification manuelle des fichiers .puml. L’organigramme de la page 7 est modifiable dans PowerPoint. Sa version française est dans diagrams/imrasoft.svg.

Les captures des trois rôles proviennent de la version locale tmp/ux-preview reliée à l’API du projet sur une base PostgreSQL éphémère. Les données sont fictives. La capture de l’assistant provient du rapport anonymisé. Les mesures de septembre 2026 sont historiques. Les logos techniques proviennent de https://github.com/devicons/devicon/tree/master/icons.

La régénération des diapositives ne nécessite ni serveur ni accès réseau. Pour refaire les captures uniquement, demo.ps1 nécessite le dépôt complet, Docker, Chrome, Playwright et le build frontend local. Le script report.py concerne uniquement le chapitre 1 du rapport LaTeX et réécrit sa section IMRASOFT.
