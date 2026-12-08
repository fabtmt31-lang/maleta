# La Maleta Occitana — proposition v1.92

Retours de Fabien sur la v1.91 :
- Qué ausisses ? : le mot écrit doit devenir un **indice**, et n'apparaître qu'à la **moitié du temps**.
- Calandreta golut : **retravailler le visuel**.
- Recòrds : une vraie **gestion des scores** dans la configuration (supprimer une période, remettre à zéro…).

Cette note décrit les propositions. Rien n'est encore développé. Les maquettes sont dans `docs/maquettes/v1.92/`.

---

## 1. Qué ausisses ? — le mot écrit devient un indice

Aujourd'hui, il n'y a pas de limite de temps par mot, et le mot s'affiche toujours au bout de 5 s. Pour qu'il y ait une « moitié du temps », il faut un **temps par mot**.

Maquettes : `3-que-ausisses-avant-indici.png` (avant l'indice) et `4-que-ausisses-indici.png` (indice affiché).

**Temps par mot**
- Le temps par mot est réglable : 10, 15, **20 s** (par défaut) ou 30 s.
- Un anneau autour du haut-parleur se vide, avec les secondes restantes. Il passe au rouge après l'indice.
- Temps écoulé : la réponse compte comme fausse et la bonne image est montrée, comme pour une erreur.

**L'indice**
- Avant l'indice, un cadre en pointillés affiche « 💡 Indici dins 4 s ».
- À la moitié du temps, le cadre se remplit : « 💡 Indici : « lo fromatge » ».
- Option à trancher : afficher dès le début des tirets à la place des lettres (« lo _ _ _ _ _ _ _ _ »). C'est déjà un petit indice (la longueur du mot). Je propose de le **désactiver par défaut**.

**Points**
- **+2** pour une bonne réponse avant l'indice.
- **+1** pour une bonne réponse après l'indice.
- **0** pour une erreur ou un temps écoulé.
- La pastille à droite de l'indice affiche ce que vaut la réponse.
- Le score de fin devient « 14 ponches » (sur 20) au lieu de « 7/10 ». Le temps total départage toujours les égalités.

**Réglages** (Configuracion > Jòcs > Qué ausisses ?)
- Temps par mot.
- Indice à la moitié du temps (oui / non).
- Points doublés avant l'indice (oui / non).
- Tirets du mot avant l'indice (oui / non).

**Variante NFC** : même fonctionnement (anneau, indice à mi-temps, points).

---

## 2. Calandreta golut — nouveau visuel

Maquettes : `1-calandreta-golut-decor.png` (le jeu) et `2-calandreta-alauza-poses.png` (le personnage).

**Décor**
- Le décor est un paysage du Sud-Ouest, en couches :
  - ciel en dégradé, soleil et nuages qui défilent lentement ;
  - collines lointaines, puis plus proches ;
  - un petit village avec son clocher et le drapeau occitan ;
  - des cyprès et un olivier.
- Le sol est une prairie avec des touffes d'herbe et des fleurs.
- Sous chaque objet qui tombe, une **ombre** grandit au sol pour montrer où il va tomber. Ça aide les plus petits.
- Des **traits de vitesse** derrière les objets les plus rapides.

**L'alouette (« l'alauza »)**
- Elle est redessinée : plus ronde, de grands yeux, des joues roses, la huppe, l'écharpe Calandreta jaune et rouge.
- 4 poses :
  - repos : elle cligne de l'œil, sa huppe bouge ;
  - attrape : bec ouvert, des étoiles jaillissent ;
  - saut : ailes levées ;
  - « Ops ! » : plumes ébouriffées, yeux en croix, quand elle attrape un mauvais objet.
- Elle se tourne vers où elle va et trottine (pattes animées).
- Petite danse à la fin quand le recòrd est battu.

**Bandeau du haut**
- À gauche, une grande étiquette avec un bouton 🔊 (réécouter) : « ATRAPA **LA POMA** » et le français en petit.
- La **sèria** est une pastille rouge penchée, « ×3 🔥 · +15 per pòma ». Elle n'apparaît qu'à partir de 3 bons d'affilée.
- Torn et Ponches sont gardés.
- La **barre de temps** est découpée en tours. Une petite alouette avance dessus.

**Avant et après la partie**
- « 3, 2, 1… Zo ! » avant le premier mot, avec le rappel des boutons.
- Les gros textes de points (« +10 · sèria +15 ») sont plus lisibles : contour clair et légère montée.

**Les dessins des objets** : ils restent ceux de l'admin (Dessin pour les jeux). Les fruits de la maquette ne servent qu'à l'illustration.

---

## 3. Gestion des recòrds

Maquette : `5-records-gestion.png`.

Aujourd'hui, chaque jeu a un onglet Recòrds avec deux boutons : « remettre le jour à zéro » et « tout effacer ». Je propose une **page à part : Configuracion > Recòrds**, pour tous les jeux.

**En haut**
- Chiffres de la période : nombre de recòrds, journées, meilleur score, événement en cours.
- **Filtres**, à combiner :
  - période : Aujourd'hui · Événement en cours · 7 derniers jours · Ce mois · Du … au … · Tout ;
  - jeu ;
  - recherche par initiales.

**Journées** (colonne de gauche)
- La liste des jours qui ont des recòrds, avec le nombre de scores.
- Cliquer un jour pour ne voir que lui ; **Supprimer** efface cette journée.

**Tableau des scores**
- Colonnes : rang, jeu, initiales, score, temps, date et heure.
- **Corriger des initiales** (✎), par exemple pour un mot mal placé.
- **Sélection multiple** : retirer plusieurs scores, ou changer leurs initiales d'un coup.

**Remettre à zéro**
- Effacer les recòrds d'un jeu, ou de tous, sur une période choisie (aujourd'hui, la période filtrée, tout).
- Le bouton annonce le nombre de scores effacés (« Effacer 42 recòrds… »), et une confirmation est demandée.
- Une **sauvegarde** automatique est faite avant, comme pour un import « Remplacer ».

**Réglages**
- **Classement « du jour »** : par jour du calendrier (comme aujourd'hui) ou par **événement**.
  - Avec « événement », le bouton **✦ Nouvel événement** démarre un nouveau classement, avec un nom, par exemple « Fèsta d'Òc ».
  - Pratique pour un salon de 3 jours : le tableau « du jour » couvre tout le salon, et on repart à zéro au salon suivant sans rien effacer.
- **Durée de conservation** : 1 mois, 6 mois, 1 an ou 2 ans (aujourd'hui fixée à 2 ans).
- **Initiales refusées** : une liste de mots (PIPI, CACA…). Sur la borne, ils sont remplacés par « ??? ».

**Export CSV** des scores filtrés, par exemple pour annoncer les gagnants.

L'onglet Recòrds de chaque jeu garde ses interrupteurs (activer, diaporama). Il affiche le top 10 et un lien « Gérer tous les recòrds → ».

---

## 4. Questions à trancher

1. **Qué ausisses ?**
   - Points doublés avant l'indice (+2 / +1), ou garder 1 point par bonne réponse ?
   - Temps par mot de 20 s par défaut : ça te va ?
   - Tirets du mot avant l'indice : oui ou non ?
2. **Calandreta golut**
   - Le décor « paysage avec village » te plaît-il, ou préfères-tu autre chose (cour de l'école Calandreta, jardin potager…) ?
   - Le « 3, 2, 1… Zo ! » au départ : oui ?
3. **Recòrds**
   - Garder le classement par jour du calendrier, ou passer par défaut au mode « événement » ?
   - La liste d'initiales refusées : utile ?
   - L'export CSV : utile ?
