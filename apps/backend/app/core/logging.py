"""Configuration de journalisation du backend."""

from __future__ import annotations

import logging


def configure_logging(debug: bool = False) -> None:
    """Configure un format lisible sans journaliser la configuration sensible."""
    logging.basicConfig(
        level=logging.DEBUG if debug else logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
