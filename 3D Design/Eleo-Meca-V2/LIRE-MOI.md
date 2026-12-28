# Eleo V2 mécanique — prototype du 28 décembre 2026

Utiliser les 16 fichiers du dossier STL à 100 %, en millimètres. Chaque pièce est orientée individuellement sur le plateau. Les deux fichiers « mirror » constituent le second bras. Assemblage.3mf conserve les positions relatives pour examiner le montage. Il ne contient aucun profil d’impression. Le STEP et l’ancienne archive Eleo-STL.zip décrivent la version précédente.

## Modifications et mesures

| Zone | Variante V2 |
|---|---|
| Base Bottom | Rebord inférieur arasé de 0,271 mm. La première coupe à 0,10 mm couvre 19 510 mm², contre 100 auparavant. Ne plus abaisser la pièce dans le trancheur. |
| Base Top | Trois passages Ø3,4 et lamages Ø6,5 profonds de 0,61 mm. Portée de 1,39 mm au lieu de 0,23. Les têtes dépassent du couvercle. |
| Pivot | Bague médiane ramenée de 1,146 à 1 mm. Trois bagues centrées dans le modèle, jeu axial total de 0,529 mm, soit 0,265 par face en position centrée. Jeu radial minimal proche de 0,29 mm. La position réelle dépend des appuis et du serrage. |
| Torse | Deux passages Ø3,4 et logements Ø6,2 à l’arrière. Deux passages Ø3,4 dans les plots avant portant la tête. Avant-trous Ø2,529 conservés dans les pièces réceptrices. |
| Épaules | Dégagement extérieur Ø19,36 sur chaque côté, limité à la partie au-delà de 46,5 mm du plan médian. Vérifier le maintien des servos réels. |
| Bras | Excès de matière retiré sur le joint de la partie inférieure, puis duplication en miroir des deux éléments. |
| Tête | Évidement local de la coque inférieure près de la fixation avant. Dans le repère du montage, coque supérieure et DS1/DS2 décalés de +0,16 en Y et +0,15 en Z. DS2 avancé de 0,20 supplémentaire en Y. Jeu minimal de 0,095 entre coques, de 0,130 pour DS2 et de 0,286 pour DS1. Vérifier à blanc la fermeture et la fonction des pièces DS. |
| Ornement | Profil allongé progressivement vers le haut de 1,08 mm au maximum. Jeu minimal de 0,164 mm avec le torse. Prévoir une fixation adaptée à cet espace. |

## Avant d’imprimer la série

1. Vérifier le plateau utile pour les disques de 160,25 mm, plus la bordure éventuelle. Essai proposé en PLA avec buse de 0,4 mm et couches de 0,20 mm. Imprimer les trois bagues à plat sans support, mesurer leurs cinq couches et retirer le bourrelet éventuel. Tester leur rotation sous charge.
2. Contrôler les vis sur une éprouvette. La simulation accepte une tête cylindrique Ø6 × 3 mm aux sept positions dans les coques adjacentes. Les avant-trous sont lisses. Valider le filetage et la tenue dans le PLA. Une M3 de 10 mm sous tête engage environ 8,57 mm dans le plot de base sur 8,96 disponibles, sans rondelle. Contrôler la profondeur réelle. Pour la tête, le passage libre part de l’intérieur du torse. Pour les deux fixations latérales, introduire les vis par le dos.
3. Vérifier les supports dans le trancheur pour le torse, les coques de tête, les bras et l’ornement. Prévoir une bordure pour les petites assises. Garder les ouvertures et les logements accessibles. La base, le couvercle, DS1 et DS2 sont à examiner d’abord sans support.
4. Monter à blanc avant serrage. La distance minimale tête/torse reste de 0,025 mm sur une zone d’appui. Contrôler le passage des câbles et la liberté des bras à la main avant calibration. Les angles ci-dessous sont relatifs à la pose du modèle et ne doivent pas être recopiés dans la configuration des servos.

## Vérifications numériques

Les 16 STL ont été réimportés dans SolidCraft via MCP sans erreur ni avertissement. Chacun forme un volume fermé unique sans auto-intersection détectée par MeshLab. Coupes géométriques effectuées à pas de 0,20 mm. Le 3MF réouvert ne présente aucun volume commun détecté entre les 16 pièces au repos.

Rotation rigide de chaque bras autour de X passant par Y = −11,154 et Z = 0,058, de −95° à +95° par pas de 1°. Aucun contact détecté avec les coques, la base ou l’ornement aux positions testées. Marges minimales des deux côtés d’environ 0,48 mm à −90°, 1,41 mm à 0° et 0,31 mm à +90°. La marge droite tombe à 0,12 mm à +95°.

Ce contrôle ne couvre ni les positions intermédiaires entre échantillons, ni les composants électroniques, les palonniers et les câbles, ni la résistance ou les tolérances de fabrication. Aucune impression physique ni génération de G-code.
