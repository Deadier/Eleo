# Eleo — Contrôle avant impression

**Décision du 28 décembre 2026 — différer l’impression complète.** Commencer par les essais de fixation et de pivot. Les trois réparations de maillage ne corrigent pas les contacts entre pièces.

## Ajustements et collisions

Mesures en millimètres dans le repère du STEP. Un jeu est la distance minimale entre surfaces, sauf indication contraire. Un volume commun positif indique un chevauchement de matière. Il ne donne pas une épaisseur à retirer.

| Interface | Mesure | Conséquence pratique |
|---|---|---|
| Head top / Head bottom | 7,51 mm³ communs dans le STEP, 10,18 mm³ sur les STL recalés | Examiner la fixation avant. Le chevauchement CAO se situe dans X [−6,73 à 7,81], Y [14,15 à 15,91], Z [25,08 à 25,88]. Contrôler cette zone en coupe avant toute retouche. |
| Ornement / Front body | 138,40 mm³ communs dans le STEP, entre Y 5,39 et 9,47 | Vérifier le logement supérieur et le mode de fixation. Le STL d’ornement diffère en dimensions et en volume du STEP (1 150 contre 1 219 mm³ environ). En position STL brute, le recouvrement vaut 233,88 mm³. Ne pas appliquer automatiquement la découpe du STEP. |
| Head bottom / Front body | 0,024 au plus près, sans pénétration CAO | Surface d’appui possible. Faire un montage à blanc et contrôler la fermeture avant serrage. |
| Coques du torse | Contact, sans volume commun CAO | Ébavurer les plans de joint. |
| Deux parties du bras droit | Contact sans volume commun CAO, 0,018 mm³ commun sur les STL | Écart compatible avec la facettisation. Contrôler le joint à sec. |
| Bras droit / torse au repos | 1,02 au minimum sur les STL | La marge diminue en rotation. |
| Bagues Inside / Middle et Middle / Outside | 0,300 radial nominal chacune, environ 0,292 et 0,291 sur les STL | Imprimer les trois à plat et tester ensemble. Éliminer le bourrelet de première couche. |
| Inside et Outside / Base Top | 0,044 axial | Risque de frottement si elles doivent tourner librement. |
| Middle / Front body | 0,023 axial sur les STL | Risque de serrage. L’épaisseur modélisée de 1,146 est sensible à l’arrondi des couches. |
| DS1 et DS2 / Head top | 0,286 et 0,026 sur les STL recalés | DS2 est très proche de la coque. Confirmer leur rôle avant impression, ces deux solides ne sont pas identifiés séparément dans le STEP. |

**Pivot de base.** La distance entre le couvercle et le corps est de 1,529. Les bagues intérieure et extérieure ont 1,00 d’épaisseur et la centrale 1,146. Les jeux ci-dessus dépendent de leur position axiale. Vérifier la mobilité sous le serrage prévu. Pour une interface devant rester libre, tester d’abord 0,20 à 0,30 de jeu par côté sur une éprouvette PLA. Cette cible d’essai dépend de la machine. Conserver les appuis voulus.

**Bras.** Le STEP contient deux bras. Prévoir un second jeu des deux STL de main en miroir suivant X. Simulation rigide des deux côtés, de −95° à +95° par pas de 1°, autour de X passant par Y = −11,154 et Z = 0,058. Zéro désigne la pose CAO. Les deux bras touchent le torse dès −90° et +83° dans les échantillons. À +75°, le bras droit n’a déjà plus que 0,24 de marge. Le moyeu Ø13,892 est décentré d’environ 0,25 par rapport à l’ouverture Ø17,892. Ces angles géométriques ne sont pas des consignes servo. Vérifier manuellement la course avec palonniers et câbles, puis suivre la [calibration](../ADVANCED_GUIDE.md).

## Visserie

- Les trois axes du couvercle coïncident avec ceux de la base. Passage Ø2,90, lamage Ø5,24 profond de 1,77, avant-trou Ø2,529 profond de 8,96. Le fond du lamage ne laisse que 0,23 de matière, soit environ une couche. Mesurer la tête de la vis. Une M3 de 10 sous tête, assise au fond du lamage, dépasserait la profondeur cylindrique disponible d’environ 0,8. Vérifier le fond et renforcer la portée avant serrage.
- Les deux axes tête/torse sont espacés de 25. Les alésages sont Ø2,529 des deux côtés. Les deux axes latéraux avant/arrière du torse sont également alignés et à Ø2,529. Ce diamètre est inférieur au diamètre nominal M3. Déterminer le côté qui doit retenir le filet et tester un passage libre de Ø3,2 à 3,4 sur l’autre côté uniquement. Vérifier l’épaisseur résiduelle avant de percer.
- Tester la visserie réelle sur une chute reproduisant le lamage. Contrôler la longueur utile sous tête avant de retenir les M3 de 10 et 15 du guide.

## Impression FDM en PLA

Hypothèse de travail avec buse de 0,4 et couches de 0,20. Les directions indiquent la face tournée vers le plateau dans le repère d’origine de chaque STL. Les hauteurs sont celles des orientations testées. La colonne de droite donne le maximum de surface d’une couche dépassant de plus de 0,20 le contour de la précédente, en mm². Cet indicateur inclut les ponts et ne détermine pas seul les supports nécessaires.

| Pièce | Face vers le plateau et précautions | Hauteur | Débord maximal |
|---|---|---:|---:|
| Base Bottom | −Y, ouverture en haut, traiter le rebord inférieur avant impression | 22,72 | 19 161 |
| Base Top | −Y, lamages en haut, contrôler leur fond | 2,00 | 0 |
| Supporter Inside / Middle / Outside | −Y, à plat, sans support, mesurer l’épaisseur obtenue | 1 / 1,146 / 1 | 0 |
| DS1 / DS2 | −Z, à plat, sans support | 6,51 / 7,24 | 0 |
| Back body | +Z, joint sur le plateau, vérifier les supports intérieurs | 34,85 | 201 |
| Front body | −Y, base sur le plateau, prévoir des supports extractibles | 118,36 | 823 |
| Front ornament | −Z, petite assise, bordure et supports locaux | 29,97 | 10 |
| Hand lower / upper | +X / −X, inverser pour le miroir, bordure et supports locaux | 20,51 / 38,14 | 23 / 48 |
| Head bottom | Grande face proche de −Y, normale (0, −0,997, −0,083), vérifier la grille et les cavités | 83,12 | 88 |
| Head top | −Y, vérifier les ponts intérieurs | 87,60 | 64 |

**Dessous de la base.** À 0,10 du plateau, la coupe couvre 100 mm². À 0,30 elle couvre 19 457 mm². Le rebord périphérique dépasse le fond de 0,267 environ. Si la perte de ce rebord est acceptable, placer le point bas 0,27 sous le plateau dans le trancheur. La simulation donne alors 19 510 mm² dès la première couche et un débord maximal de 24 mm². Sinon, conserver la cote et prévoir un support sous le disque. Vérifier l’aperçu avant lancement.

**Plateau.** Prévoir au minimum 160,25 × 160,25 utiles pour chaque disque, ou 170,25 × 170,25 avec une bordure de 5 tout autour, hors zones interdites. Vérifier le dégagement de la tête d’impression. Le remplissage de 40 % pour la base et 20 % ailleurs proposé dans le README ne renforce pas le fond très mince des lamages.

## Méthode et limites

Import via MCP SolidCraft de Emo V1.step (produit interne Emo bot V2 v5), contrôle des solides avec Open CASCADE et comparaison aux 14 STL de l’archive, dont les trois copies réparées. Pour le recalage, appliquer aux deux éléments de base Y′ = Y − 4,920595 et aux deux coques de tête (X′, Y′, Z′) = (X + 8,44564, Z + 22,89252, −Y − 9,89633). Les autres STL ont été laissés dans leur repère pour les comparaisons indiquées.

Intersections de maillages avec Manifold, distances et collisions avec FCL. Coupes géométriques Manifold à mi-couche sans génération de G-code. Aucune impression physique. Les mesures ne valident pas la déformation du PLA, les tolérances de la machine, les composants achetés, la carte électronique, les câbles, les palonniers ou les butées réelles. Aucun changement de géométrie ni de configuration des servos pendant ce contrôle.
