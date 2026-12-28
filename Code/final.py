"""Compatibilité avec la commande historique de lancement."""

from config import FRAME_COUNT as frame_count
from eleo import main

__all__ = ["frame_count", "main"]

if __name__ == "__main__":
    main()
