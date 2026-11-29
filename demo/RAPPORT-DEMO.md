# Le jeu de démonstration — et pourquoi il est faux exprès

> ⚠️ **TOUT CE QUI EST ÉCRIT ICI PORTE SUR DES DONNÉES FABRIQUÉES.**
> Aucun chiffre de cette page ne dit quoi que ce soit du monde. Ce jeu existe
> pour une seule raison : que les commandes de ce paquet tournent chez vous,
> sans aucune donnée réelle, et qu'on puisse voir le dispositif réussir **et**
> échouer.

## Le jeu

`demo/mesures-brutes.csv` : 24 sujets, 3 réglages par sujet, deux « méthodes »
notées sur les mêmes sujets (`methode_a` et `temoin`). Soit 144 lignes de
mesure pour 24 sujets — et cette différence est le sujet de l'objection ③.

Le fichier n'est pas livré « tel quel » : il est **produit par une graine
publiée** (`20261128`) dans `recettes/demo.py`. N'importe qui peut le
refabriquer et comparer les empreintes.

## Le résultat

`methode_a` dépasse le témoin de **1,85 point** en moyenne, par sujet.

Ce n'est pas une découverte : le fabricant du jeu ajoute 2,0 point à
`methode_a`, ligne 60 de `recettes/demo.py`. L'écart mesuré n'est pas
exactement 2,0 parce que le bruit et les 24 sujets ne le permettent pas — et
c'est justement ce que le pré-enregistrement de démonstration prédit, avec sa
tolérance.

## L'unité statistique

Un sujet est vu à trois réglages, deux méthodes : six lignes. Le moyennage se
fait **par sujet**, jamais par ligne. Compter les 144 lignes comme 144
observations indépendantes donnerait la même valeur centrale et une fourchette
bien plus serrée : de la certitude fabriquée.

📏 *Un même sujet revu à trois réglages reste un sujet.*

## Le témoin

Le même calcul, étiquettes de méthode mélangées **à l'intérieur de chaque
sujet** : il rend −0,34 point. Il ne gagne pas, donc la mesure ne fabrique pas
d'écart à partir de rien.

Le garde-fou qui le surveille a **un seul côté** (`"sens": "max"`) : il
interdit au témoin de gagner, et ne lui reproche pas de perdre. Une tolérance
symétrique l'aurait fait échouer pour avoir trop bien marché — c'est un défaut
réel, trouvé sur un scellé du laboratoire d'origine, et le test
`test_un_garde_fou_a_un_seul_cote` le garde fermé.

## Refabrication

`calcul:demo:refabricable` refabrique le jeu depuis sa graine et compare les
empreintes SHA-256. S'il rend 1, le fichier sur le disque est l'unique produit
de sa recette : il n'a pas pu être choisi parmi plusieurs tirages.

## Ce que cette démonstration NE montre pas

- aucune méthode qui marche : `methode_a` n'existe pas ;
- aucune mesure de quoi que ce soit de réel ;
- aucune des données du laboratoire dont ce paquet est extrait.
