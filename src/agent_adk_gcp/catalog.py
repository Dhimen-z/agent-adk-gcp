"""Accès au catalogue produits : `JsonCatalog` (local) ou `BigQueryCatalog` (GCP).

Le backend est choisi par la variable CATALOG_BACKEND (json | bigquery).
"""
from __future__ import annotations

import json
from importlib import resources
from typing import Protocol

from pydantic import BaseModel, Field


class Product(BaseModel):
    sku: str
    name: str
    brand: str = ""
    category: str = ""
    price: float
    ean: str
    allergens: list[str] = Field(default_factory=list)
    nutriscore: str | None = None


class Catalog(Protocol):
    def all(self) -> list[Product]: ...
    def get(self, sku: str) -> Product | None: ...
    def update(self, sku: str, field: str, value: object) -> Product: ...


class JsonCatalog:
    def __init__(self, products: list[Product] | None = None) -> None:
        if products is None:
            raw = resources.files("agent_adk_gcp").joinpath("data/catalog.json").read_text(encoding="utf-8")
            products = [Product(**p) for p in json.loads(raw)]
        self._by_sku = {p.sku: p for p in products}

    def all(self) -> list[Product]:
        return list(self._by_sku.values())

    def get(self, sku: str) -> Product | None:
        return self._by_sku.get(sku)

    def update(self, sku: str, field: str, value: object) -> Product:
        product = self._by_sku[sku]
        updated = product.model_copy(update={field: value})
        self._by_sku[sku] = Product.model_validate(updated.model_dump())
        return self._by_sku[sku]


class BigQueryCatalog:
    """Catalogue stocké dans BigQuery (table `<projet>.produits.catalog`)."""

    def __init__(self, project: str, dataset: str = "produits", table: str = "catalog", client=None) -> None:
        if client is None:
            from google.cloud import bigquery

            client = bigquery.Client(project=project)
        self.client = client
        self.table = f"{project}.{dataset}.{table}"

    def _query(self, sql: str, params: list | None = None) -> list[Product]:
        from google.cloud import bigquery

        config = bigquery.QueryJobConfig(query_parameters=params or [])
        rows = self.client.query(sql, job_config=config).result()
        return [Product(**dict(row)) for row in rows]

    def all(self) -> list[Product]:
        return self._query(f"SELECT * FROM `{self.table}`")

    def get(self, sku: str) -> Product | None:
        from google.cloud import bigquery

        rows = self._query(
            f"SELECT * FROM `{self.table}` WHERE sku = @sku LIMIT 1",
            [bigquery.ScalarQueryParameter("sku", "STRING", sku)],
        )
        return rows[0] if rows else None

    def update(self, sku: str, field: str, value: object) -> Product:
        from google.cloud import bigquery

        if field not in {"brand", "category", "price", "nutriscore"}:
            raise ValueError(field)
        kind = "FLOAT64" if field == "price" else "STRING"
        self.client.query(
            f"UPDATE `{self.table}` SET {field} = @value WHERE sku = @sku",
            job_config=bigquery.QueryJobConfig(query_parameters=[
                bigquery.ScalarQueryParameter("value", kind, value),
                bigquery.ScalarQueryParameter("sku", "STRING", sku),
            ]),
        ).result()
        return self.get(sku)


def load_catalog() -> Catalog:
    import os

    if os.getenv("CATALOG_BACKEND", "json") == "bigquery":
        return BigQueryCatalog(project=os.environ["GCP_PROJECT"])
    return JsonCatalog()
