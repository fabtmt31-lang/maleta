# v1.6 — recherche, filtres, sélection multiple, « Cric e crac » : proposition

Statut : **proposition, rien n'est développé**. Maquettes dans
[`docs/maquettes/v1.6/`](maquettes/v1.6/) (données fictives).

## 1. Recherche et filtres dans toutes les listes de l'admin

Maquettes `1-objets-recherche-selection.png`, `2-photos-filtres.png` et
`4-autres-listes.png`.

Une **barre au-dessus de chaque liste** :

- un **champ de recherche** qui filtre au fil de la frappe :
  - accents et majuscules ignorés (« fromatge » trouve « Fromatge ») ;
  - mot trouvé **surligné** ;
- des **filtres en un clic**, propres à chaque liste ;
- le **compteur** « 4 objets sur 48 » et un lien « effacer » pour tout
  remettre ;
- la recherche et les filtres **restent en place** quand on revient sur la
  page, par exemple après avoir modifié un objet.

| Liste | Recherche dans | Filtres |
|---|---|---|
| Objèctes & tags | mot occitan, français, catégorie, n° de tag | catégorie (menu), actifs / inactifs, sans tag NFC, sans image, sans son |
| Fotos & vidèos | légende, nom du fichier | photos / vidéos / affiches, inactifs |
| Ven de l'occitan ? | mot, explication, source | vient de l'occitan / autre origine, inactifs |
| Quiz & Duèl | question, réponses, explication, source | sans explication, sans source, inactives |
| Vilatges | nom français ou occitan | inactifs |
| Bibliotèca dels jòcs | titre | console, sans jaquette |
| Mediatèca | nom du fichier | (inchangée, déjà triée par dossier) |

Le filtrage se fait **dans la page**, sans la recharger : c'est instantané,
même avec quelques centaines de lignes.

## 2. Sélection multiple et actions groupées

Maquettes `1-objets-recherche-selection.png` et `3-suppression-confirmation.png`.

- Une **case à cocher** par ligne.
- La case de l'en-tête coche **les lignes affichées** (donc le résultat
  d'une recherche ou d'un filtre).
- Quand au moins une ligne est cochée, une **barre d'actions** apparaît :
  « n sélectionné(s) », Activer, Désactiver, **Supprimer…**, « tout
  désélectionner ».
- Actions en plus selon la liste :
  - Objets : **changer la catégorie** ;
  - Photos : marquer ou démarquer **« affiche »**.
- **Suppression** :
  - une fenêtre de confirmation rappelle le nombre et les noms ;
  - une **sauvegarde complète** est faite juste avant (comme pour un import
    « Remplacer »), donc tout reste récupérable ;
  - les fichiers liés sont supprimés avec : images et sons des objets,
    fichiers des photos et vidéos, jeux et jaquettes de la bibliothèque.
- Les cases cochées restent cochées quand on change de recherche ou de
  filtre, et le compteur les compte toutes.

## 3. Écran de fin : « Cric e crac, es acabat ! »

Maquette `5-fin-cric-e-crac.png`. Le grand titre de fin de **tous les jeux**
devient « Cric e crac, es acabat ! » :

- Tròba ;
- Ven de l'occitan ;
- Duèl ;
- Memòria et Vilatges ;
- Quiz.

Il remplace « Fin de la manche ! », « Fin del Duèl ! », « Fin de la
partida ! » et « Fin del Quiz ! ». Le nom du jeu reste au-dessus, en petit.

## 4. Questions à trancher avant le développement

1. **Filtres** du tableau §1 : OK, ou d'autres à ajouter ?
2. **Actions groupées** : Activer / Désactiver / Supprimer partout, plus
   « changer la catégorie » (objets) et « affiche » (photos). D'autres ?
3. **« Cric e crac, es acabat ! »** : texte fixe, ou modifiable dans
   Configuracion > Tèxtes de la borna (comme les autres textes) ?
