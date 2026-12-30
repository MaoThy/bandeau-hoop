# Bandeau de war Hoop

Bandeau OBS pour les wars Mario Kart World. Il lit en direct les scores saisis avec Quaxly dans le salon `Commandes-Bots`. Il ne modifie rien.

1. Tester sur son PC

Décompressez le dossier, puis double-cliquez sur `test.html`. La page doit afficher « Connecté à Quaxly ».

2. Mettre en ligne sur GitHub

1. Créez un dépôt **public** nommé `bandeau-hoop` (bouton **New repository**), sans cocher d'autre option.
2. Cliquez sur **uploading an existing file**, puis glissez tout le **contenu** du dossier (pas le dossier lui-même). Validez avec **Commit changes**.
3. Vérifiez que le dossier `.github` apparaît dans la liste. Sur Mac il est masqué : `Cmd + Maj + .` l'affiche dans le Finder.
4. Dans **Settings > Pages**, choisissez **Source : GitHub Actions**.
5. Dans **Actions**, ouvrez **Bandeau (logos et mise en ligne)**, puis **Run workflow**. Si un premier essai apparaît en rouge, c'est normal : il a démarré avant l'étape 4.

La page est ensuite en ligne à l'adresse `https://VOTRE-PSEUDO.github.io/bandeau-hoop/`.
La page de test est à l'adresse `https://VOTRE-PSEUDO.github.io/bandeau-hoop/test.html`.

3. Ajouter dans OBS

1. Masquez l'ancienne source Quaxly.
2. Ajoutez une source **Navigateur** avec l'adresse de la page, largeur **1920**, hauteur **1080**.
3. Placez-la au-dessus du jeu. Le fond est transparent et rien ne s'affiche hors war.

Le bandeau reste affiché 20 secondes après l'arrêt d'une war.

## Logos des équipes

Le bandeau cherche le logo dans cet ordre : salon Discord des logos, puis `logos/manuels.js`, puis MKCentral.

**Ajouter ou changer un logo :** postez dans le salon des logos un message `Nom de l'équipe (TAG)` avec l'image. Il est pris en compte dans l'heure, puis affiché dès la war suivante. Pour aller plus vite : **Actions > Bandeau (logos et mise en ligne) > Run workflow**. Supprimer le message retire le logo.

**Plusieurs équipes avec le même tag :** précisez l'équipe dans `/war start`, sans choisir la suggestion de Quaxly. Par exemple `RK Unicorns` ou `x¢ Caliburn`. Le bandeau affiche `RK` avec le bon logo. Avec `RK` seul, il affiche le logo de MKCentral.

La page de test indique quel logo est utilisé.

## Autre salon Discord

Ajoutez son identifiant à la fin de l'adresse : `?salon=123456789`. Pour la page de test : `test.html?salon=123456789`. C'est le numéro à la fin du lien donné par `/war start`.
