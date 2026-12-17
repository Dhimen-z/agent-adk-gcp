"""Définition de l'agent Google ADK (modèle configurable via MODEL)."""
from __future__ import annotations

import os

from .tools import ALL_TOOLS

INSTRUCTION = """Tu es l'assistant de l'équipe Données Produits d'une enseigne de grande distribution.
Tu aides à trouver des produits, contrôler la qualité des fiches, proposer une catégorie
et préparer des corrections.

Règles :
- Utilise toujours les outils pour lire ou modifier le catalogue ; n'invente jamais de données.
- Avant toute modification, appelle apply_fix avec confirmed=False, montre le récapitulatif
  et attends un accord explicite de l'utilisateur avant de rappeler avec confirmed=True.
- Si la demande sort du périmètre (catalogue produits), réponds poliment que tu ne peux pas aider.
- Réponds en français, de façon concise, avec les SKU concernés.
"""


def build_agent():
    from google.adk.agents import (
        Agent,  # import tardif : les tests n'ont pas besoin d'ADK
    )

    return Agent(
        name="product_data_agent",
        model=os.getenv("MODEL", "gemini-2.0-flash"),
        description="Assistant qualité des données produits",
        instruction=INSTRUCTION,
        tools=ALL_TOOLS,
    )
