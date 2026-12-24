# SageCare · Guide du design system

Ce guide concerne les espaces client, technicien et administration. Les exemples de l’interface de production doivent utiliser les mesures du backend. Une valeur absente reste distincte de zéro.

## Organisation

| Fichier dans src | Responsabilité |
| --- | --- |
| styles/foundations.css | Valeurs de référence, rôles sémantiques, thèmes et correspondance avec les variables des composants UI |
| styles/theme.css | Correspondance Tailwind et règles typographiques de base |
| styles/system.css | Structure de page, navigation, tableaux et compatibilité avec les écrans existants |
| styles/interactions.css | Menus, notifications, chargement et mouvement |
| styles/primitives.css | Présentation des contrôles communs, états, cartes et adaptations tactiles |
| components/common/Primitives.tsx | Button, Input, Card et Notice |
| components/common/Design.tsx | Identité, ThemeButton, TicketState et Urgency |

Charger les feuilles globales une seule fois via styles/index.css. Utiliser les variables CSS dans les modules fonctionnels. Réserver les nuances brutes à foundations.css. Le thème suit la classe dark de la racine. La préférence enregistrée a priorité sur celle du système.

## Couleur et sens

| Usage | Référence | Application |
| --- | --- | --- |
| Action | #2563EB | --action pour le bouton principal avec texte blanc, --link pour les liens |
| Navigation | #0F172A | --navigation, --nav-text et --nav-indicator. La page active porte aria-current |
| Fond | #F8FAFC | --canvas derrière les surfaces --paper. --ink pour le contenu, --muted pour les informations secondaires |
| Succès | #16A34A | --success-fg sur --success-bg pour une résolution ou un enregistrement confirmé |
| Attention | #D97706 | --warning-fg sur --warning-bg pour une attente ou une priorité haute |
| Critique | #DC2626 | --critical pour une action destructive, --critical-fg sur --critical-bg pour une erreur |
| Progression | Violet | --progress-fg et --progress-bg pour un ticket en cours |
| Neutre | Ardoise | --neutral-fg et --neutral-bg pour une clôture |

Dans les tickets, la priorité et le statut restent indépendants. Utiliser TicketState et Urgency avec les valeurs de l’API. Garder le libellé visible avec son indicateur. Une teinte de référence ne convient pas forcément à du texte sur blanc.

## Composition

- Inter variable locale, de 400 pour le texte courant à 700 pour les titres. Les nombres des tableaux sont tabulaires. Employer --size-body pour le texte, --size-label pour les contrôles compacts et --size-caption pour les métadonnées. Garder les titres dans un ordre logique, avec un h1 par page.
- Échelle de 4 px. --space-2 sépare icône et texte, --space-3 rapproche les éléments liés, --space-4 sépare les cartes, --space-5 sert au remplissage des cartes et --space-6 sépare les sections.
- Bordure décorative de 1 px avec --line. Employer --field-line pour distinguer un champ. Utiliser --corner-control pour les champs et boutons, --corner-panel pour les cartes et --corner-pill pour les badges.
- Élévation croissante avec --shadow-panel, --shadow-float et --shadow-modal. Ne donner un effet de survol qu’aux éléments interactifs ou qui contiennent une action.
- Icônes Lucide de 16 à 20 px, trait régulier. Masquer les icônes décoratives aux lecteurs d’écran. Nommer chaque bouton sans texte avec aria-label. Une infobulle complète le nom accessible.

## Composants et comportement

~~~tsx
import { Button, Card, Input, Notice } from "@/components/common/Primitives"

<Card>
  <label htmlFor="subject">Objet</label>
  <Input id="subject" name="subject" required />
  <Button type="submit" variant="primary" busy={saving}>
    {saving ? "Enregistrement…" : "Enregistrer"}
  </Button>
  {saved && <Notice tone="success">Modifications enregistrées.</Notice>}
</Card>
~~~

- Button est de type button par défaut. Employer primary pour l’action principale, secondary pour une alternative, quiet pour une action discrète et danger pour une action destructive. Associer busy à un libellé explicite. Utiliser un lien pour naviguer.
- Input transmet les propriétés HTML et la référence. Garder un vrai label, relier l’aide ou l’erreur avec aria-describedby et définir aria-invalid si nécessaire. Ne pas effacer les brouillons après une erreur.
- Conserver les en-têtes des tableaux et le sens des lignes sur mobile. Donner un nom aux actions répétées, par exemple en intégrant la référence du ticket. Indiquer le tri actif avec aria-sort. Préserver les filtres à la pagination.
- ConfirmAction utilise une boîte de dialogue native. Nommer la ressource, décrire la conséquence et choisir un verbe précis. Le retour et Échap doivent rester possibles avant la validation. Les permissions et transitions restent contrôlées par le serveur.
- Utiliser LoadingState pendant une lecture, EmptyState avec une action utile en l’absence de résultat, ErrorState avec onRetry si la tentative peut être répétée. Utiliser Notice pour une information qui doit rester visible.
- Feedback et Sonner signalent les écritures déclarées dans services/actionFeedback.ts après la réponse. Garder les lectures silencieuses. Ne pas envoyer de jetons, de contenu métier ni de messages serveur bruts dans les toasts. Une progression indéterminée convient lorsque le serveur ne fournit aucun pourcentage.
- Pour Recharts, utiliser --plot-blue, --plot-green, --plot-violet, --plot-orange et --plot-red. Ajouter légende, période, unités, infobulle, navigation clavier et alternative tabulaire. Les valeurs doivent rester consultables sans survol.
- Privilégier opacity et translate. --time-press vaut 90 ms, --time-fast 140 ms et --time-panel 170 ms. Respecter prefers-reduced-motion en CSS et en JavaScript. Limiter le mouvement aux changements utiles. Ctrl ou Cmd + K ouvre la navigation, les flèches parcourent ses résultats et Ctrl ou Cmd + / cible la recherche des tickets ou des articles quand elle est disponible.

## Vérifications avant intégration

Depuis apps/frontend, exécuter pnpm exec vitest run src/styles/foundations.test.ts puis pnpm exec vitest run et pnpm exec vite build. Les tests calculent les contrastes des paires déclarées dans le fichier de test, en clair et en sombre. Ajouter chaque nouvelle paire aux tests.

Pour viser WCAG 2.2 AA, contrôler au minimum 4,5:1 pour les textes ordinaires, 3:1 pour les grands textes et les indicateurs visuels nécessaires, et une cible de 24 × 24 px au minimum hors exceptions. Privilégier 40 à 44 px pour les contrôles courants. Tester également au clavier, à 200 % de zoom et sur 320 px de largeur, avec un lecteur d’écran et avec réduction des animations. Vérifier que le focus reste visible et dégagé, que chaque action par glissement a une alternative et que les erreurs sont annoncées. Les tests de palette ne certifient pas la conformité d’un parcours complet.
