"""Outils métier exposés à l'agent ADK.

ADK lit la signature et la docstring de chaque fonction pour décrire l'outil au modèle :
garde des types simples et des docstrings précises. Chaque outil renvoie un dict
avec une clé "status" ("ok" / "error" / "needs_confirmation").
"""
from __future__ import annotations

import re

from .catalog import load_catalog

CATALOG = load_catalog()

TAXONOMY = {
    "Crèmerie": ["Lait", "Yaourts", "Fromages blancs", "Fromages"],
    "Épicerie salée": ["Pâtes", "Riz", "Conserves"],
    "Boissons": ["Jus", "Eaux", "Sodas"],
    "Hygiène": ["Corps", "Cheveux"],
}

KEYWORDS = {
    "Crèmerie > Lait": ["lait"],
    "Crèmerie > Yaourts": ["yaourt"],
    "Crèmerie > Fromages blancs": ["fromage blanc"],
    "Épicerie salée > Pâtes": ["pâtes", "penne", "spaghetti"],
    "Épicerie salée > Riz": ["riz"],
    "Boissons > Jus": ["jus"],
    "Boissons > Eaux": ["eau"],
    "Hygiène > Corps": ["gel douche", "savon"],
}

EDITABLE_FIELDS = {"brand", "category", "price", "nutriscore"}


def search_products(query: str, max_results: int = 5) -> dict:
    """Recherche des produits du catalogue par mots du nom, de la marque ou de la catégorie.

    Args:
        query: texte libre, ex. "lait" ou "crèmerie".
        max_results: nombre maximum de produits renvoyés (1 à 20).
    """
    terms = [t for t in re.split(r"\W+", query.lower()) if t]
    if not terms:
        return {"status": "error", "message": "Requête vide."}
    max_results = max(1, min(max_results, 20))
    hits = []
    for p in CATALOG.all():
        text = f"{p.name} {p.brand} {p.category}".lower()
        score = sum(t in text for t in terms)
        if score:
            hits.append((score, p))
    hits.sort(key=lambda h: -h[0])
    return {"status": "ok", "products": [p.model_dump() for _, p in hits[:max_results]]}


def audit_product(sku: str) -> dict:
    """Contrôle la qualité d'une fiche produit et liste les anomalies.

    Vérifie : marque et catégorie renseignées, prix positif, EAN à 13 chiffres
    avec clé de contrôle valide, Nutri-Score présent pour l'alimentaire.

    Args:
        sku: identifiant produit, ex. "LAI-002".
    """
    p = CATALOG.get(sku)
    if p is None:
        return {"status": "error", "message": f"SKU inconnu : {sku}"}
    issues: list[str] = []
    if not p.brand:
        issues.append("marque manquante")
    if not p.category:
        issues.append("catégorie manquante")
    if p.price <= 0:
        issues.append(f"prix invalide ({p.price})")
    if not _valid_ean13(p.ean):
        issues.append(f"EAN invalide ({p.ean})")
    if not p.category.startswith("Hygiène") and p.nutriscore is None:
        issues.append("Nutri-Score manquant")
    return {"status": "ok", "sku": sku, "issues": issues, "is_complete": not issues}


def propose_category(sku: str) -> dict:
    """Propose une catégorie de la nomenclature pour un produit, à partir de son nom.

    Args:
        sku: identifiant produit.
    """
    p = CATALOG.get(sku)
    if p is None:
        return {"status": "error", "message": f"SKU inconnu : {sku}"}
    name = p.name.lower()
    for category, words in KEYWORDS.items():
        if any(w in name for w in words):
            return {"status": "ok", "sku": sku, "current": p.category, "proposed": category}
    return {"status": "ok", "sku": sku, "current": p.category, "proposed": None}


def apply_fix(sku: str, field: str, value: str, confirmed: bool = False) -> dict:
    """Applique une correction à une fiche produit. Nécessite une confirmation humaine.

    Appelle d'abord avec confirmed=False pour obtenir un récapitulatif, montre-le
    à l'utilisateur, et ne rappelle avec confirmed=True qu'après son accord explicite.

    Args:
        sku: identifiant produit.
        field: un champ parmi brand, category, price, nutriscore.
        value: nouvelle valeur (texte ; converti en nombre pour price).
        confirmed: True seulement après accord explicite de l'utilisateur.
    """
    p = CATALOG.get(sku)
    if p is None:
        return {"status": "error", "message": f"SKU inconnu : {sku}"}
    if field not in EDITABLE_FIELDS:
        return {"status": "error", "message": f"Champ non modifiable : {field}"}
    new_value: object = value
    if field == "price":
        try:
            new_value = float(value)
        except ValueError:
            return {"status": "error", "message": f"Prix non numérique : {value}"}
        if new_value <= 0:
            return {"status": "error", "message": "Le prix doit être positif."}
    if field == "category" and new_value not in KEYWORDS:
        return {"status": "error", "message": f"Catégorie hors nomenclature : {value}"}
    old = getattr(p, field)
    if not confirmed:
        return {"status": "needs_confirmation", "sku": sku, "field": field, "old": old, "new": new_value}
    CATALOG.update(sku, field, new_value)
    return {"status": "ok", "sku": sku, "field": field, "old": old, "new": new_value}


def _valid_ean13(ean: str) -> bool:
    if not (len(ean) == 13 and ean.isdigit()):
        return False
    digits = [int(c) for c in ean]
    checksum = sum(d * (3 if i % 2 else 1) for i, d in enumerate(digits[:12]))
    return (10 - checksum % 10) % 10 == digits[12]


ALL_TOOLS = [search_products, audit_product, propose_category, apply_fix]
