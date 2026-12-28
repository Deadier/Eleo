# Architecture et validation d'Eleo

## Exécution

[Le contrôleur](Code/advanced_emo.py) est commun à l'entrée historique et au programme avancé. [Le script d'origine](docs/legacy/final.py.txt) est conservé comme référence. Les anciens utilitaires de processus restent disponibles pour compatibilité. Le contrôleur ne crée plus de processus Python pour les émotions.

- La boucle principale lit les capteurs et consomme les événements dans leur ordre d'arrivée. L'arrêt est prioritaire et annule les commandes antérieures en attente.
- Les mouvements, les jeux et le rendu avancent sur une horloge monotone. Chaque étape de rendu traite au maximum une image. Une nouvelle interaction remplace immédiatement la trajectoire et l'animation courantes.
- Les deux implémentations de carte exposent les mêmes opérations de lecture, d'affichage, de réglage et de mouvement. Seule la carte Raspberry importe les pilotes matériels. Un seul objet possède le bus SPI et le LCD.
- Le microphone optionnel s'exécute dans un fil dédié. Le contrôleur gère la lecture d'un seul effet ou message audio à la fois. Les signaux SIGINT et SIGTERM déclenchent la sortie de boucle et la libération des ressources.

## Tests

Depuis la racine, dans l'environnement de simulation, installez `pytest>=7` et `numpy` pour exercer également les conversions RGB565 des deux pilotes LCD.

```bash
python3 -m pip install 'pytest>=7' numpy
python3 -m pytest -q
xvfb-run -a python3 -m pytest -q
bash -n install_advanced.sh
./install_advanced.sh --dry-run --service --voice --lcd 2.4
```

La commande Xvfb permet d'exécuter le test Tk sans écran physique. Si X11 ou NumPy manque, pytest indique les scénarios ignorés. Les tests de pilote utilisent des bus simulés. La validation sur le montage suit la [procédure matérielle](ADVANCED_GUIDE.md#vérification-sur-le-montage).

## Pistes pour une prochaine version

| Capacité | Première étape proposée | Condition de validation |
| --- | --- | --- |
| Personnalité | Varier les réactions locales à partir du mode et du dernier événement | Les mêmes capteurs et interruptions restent prioritaires |
| Mémoire | Conserver uniquement les préférences choisies par l'utilisateur | Effacement possible et absence de transcription persistante |
| Conversation | Évaluer la transcription hors ligne sur le modèle de Pi retenu | Mesurer la latence et la mémoire tout en testant les interactions physiques |
| Autonomie | Identifier une jauge compatible et relever les valeurs réelles | Comparer les relevés à une référence avant d'afficher un pourcentage |

Ces évolutions ne font pas partie du programme actuel.
