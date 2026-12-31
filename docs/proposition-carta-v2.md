# Proposition : « Ont es ? » v2

**Développée dans la v1.99** (pictos A ; nom en occitan, français quand la phrase est
écrite). Texte d'origine, avant développement. Maquettes : `docs/maquettes/carta-v2/` (les vraies pages
de la v1.98, retouchées ; source `src/maquettes.js`). Les phrases « Aquí manjam amb los
amics. », « Aquí apreni. » et « Aquí espèri lo tren. » sont des exemples à faire relire.

## Sur la borne

1. **Pictos plus légers** (`1-pictos.png`). A (conseillé) : petits ronds de 27 px au lieu de
   38, sans ombre ni trait. B : pictos sans rond. C : simples points, picto visible
   seulement quand on est dessus. La zone à toucher reste large. Le trait et le point rouge
   de la vraie porte n'apparaissent que sur le lieu choisi.
2. **Plus de petite calandreta** autour du viseur : un simple cercle rouge, plus fin.
3. **Voir le lieu avant de valider** (`2-seleccion.png`). Flèches ou premier toucher : le
   lieu grossit et son nom s'affiche à côté. Bouton 1, « Aquí ! » ou second toucher : on
   valide. L'étiquette se place du côté où elle cache le moins de lieux.
   Le nom est en occitan ; le français arrive en même temps que la phrase écrite.
   Le nom du commerce reste réservé au lieu trouvé. L'option « petits » ne sert plus à
   montrer le nom : elle garde seulement le texte dès le début.
4. **Plusieurs bonnes réponses** (`3-doas-responsas.png`) : toutes s'allument avec leur nom.

## Dans l'admin

5. **Onglet Frasas** (`4-admin-frasas.png`), en premier : toutes les phrases avec leur son,
   leurs lieux, leur état ; filtres « sans son », « sans lieu », « plusieurs réponses ».
6. **Fiche d'une phrase** (`5-admin-frasa.png`) : textes, son, message, et les bonnes
   réponses choisies sur la carte ou dans la liste. Un lieu peut servir à plusieurs phrases.
7. **L'onglet « Tipes de lòcs » disparaît** : picto, nom occitan, nom français et son du nom
   passent sur la fiche du lieu, avec des modèles tout prêts (boulangerie, coiffeur…).
   Si on ajoute un second coiffeur, l'admin propose de l'ajouter aux phrases du premier.
8. **Carte agrandissable** (`6-admin-zoom.png`) : de ×1 à ×8, molette, pincement ou boutons ;
   glisser le fond pour se déplacer ; petite vue d'ensemble ; flèches du clavier pour ajuster.
   Les pictos gardent leur taille. Même carte dans la fiche d'un lieu et d'une phrase.
   Le fond d'origine reste net ; une image personnelle devient floue si elle est petite.

## Passage depuis la v1.98

- Chaque phrase reçoit automatiquement tous les lieux de son type : le jeu ne change pas.
- Les anciens exports restent importables.
- Une partie tire des phrases, en évitant deux fois la même réponse.

## À décider

- Pictos : A, B ou C.
- Nom affiché avant de valider : occitan seul puis français (conseillé), ou les deux d'emblée.
