# SageCare • Guide des interfaces

## Fondations

Les fichiers sont importés dans l’ordre par `index.css`. Les polices variables locales Inter et Manrope incluent leurs licences dans `fonts/`. Tailwind fournit la grille et les utilitaires. `theme.css` définit les valeurs de base et `system.css` les couleurs sémantiques, les composants partagés, leurs états et leurs adaptations mobiles.

| Usage | Variable ou classe |
| --- | --- |
| Fond de page et surface | `--canvas`, `--paper` |
| Texte et informations secondaires | `--ink`, `--muted` |
| Action principale et lien | `--action`, `--link` |
| Sélection, survol et séparation | `--wash`, `--hover`, `--line` |
| Graphiques | `--plot-blue`, `--plot-green`, `--plot-violet`, `--plot-orange`, `--plot-red` |
| Navigation et recherche | `.sc-rail`, `.sc-top`, `.sc-command` |
| Indicateurs et données | `.sc-kpis`, `.sc-records`, `.sc-tickets` |

## Composants

Importer `Brand`, `ThemeButton`, `TicketState` et `Urgency` depuis `@/components/common/Design`. Passer les valeurs API aux indicateurs. Les libellés restent centralisés dans `utils/ticketLabels.ts`.

```tsx
<TicketState status={ticket.status} />
<Urgency priority={ticket.priority} />
```

Les titres utilisent Manrope et le contenu Inter. Privilégier 14 à 16 px pour la lecture et 12 à 13 px pour les métadonnées. Employer des pas de 4 px pour les marges, 16 à 24 px dans les panneaux et une bordure discrète pour les délimiter.

## Comportements

- Le thème initial respecte le système puis le choix local `sagecare.theme`. Le thème sombre est piloté par la classe `dark` sur la racine HTML.
- La navigation utilise exclusivement `navigationByRole`. Ctrl ou Cmd + K ouvre la recherche de pages. Échap ferme le dialogue. Les autorisations restent gérées par les routes et le serveur.
- Sous 1024 px, la navigation latérale devient un panneau modal. Jusqu’à 760 px, les listes de tickets et d’utilisateurs affichent les enregistrements verticalement. Lors d’un changement d’ordre des colonnes, revoir les libellés mobiles dans `system.css`.
- Tester les deux thèmes, les noms longs, les données absentes, la navigation au clavier et les tailles de 320, 768, 1024 et 1440 px. Ne jamais transmettre un état uniquement par sa couleur.

