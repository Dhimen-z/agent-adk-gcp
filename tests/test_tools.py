import importlib

import pytest

from agent_adk_gcp import tools


@pytest.fixture(autouse=True)
def fresh_catalog():
    importlib.reload(tools)
    yield


def test_search_finds_dairy():
    res = tools.search_products("lait")
    assert res["status"] == "ok"
    assert any(p["sku"] == "LAI-001" for p in res["products"])


def test_search_empty_query():
    assert tools.search_products("  ")["status"] == "error"


def test_audit_complete_product():
    assert tools.audit_product("LAI-001")["is_complete"] is True


def test_audit_detects_issues():
    issues = tools.audit_product("LAI-003")["issues"]
    assert "catégorie manquante" in issues
    assert any("EAN invalide" in i for i in issues)
    assert any("prix invalide" in i for i in tools.audit_product("EPI-002")["issues"])


def test_audit_hygiene_needs_no_nutriscore():
    issues = tools.audit_product("HYG-001")["issues"]
    assert issues == ["marque manquante"]


def test_propose_category():
    assert tools.propose_category("LAI-003")["proposed"] == "Crèmerie > Fromages blancs"


def test_apply_fix_requires_confirmation():
    res = tools.apply_fix("EPI-002", "price", "2.10")
    assert res["status"] == "needs_confirmation"
    assert tools.CATALOG.get("EPI-002").price == -2.10


def test_apply_fix_confirmed():
    res = tools.apply_fix("EPI-002", "price", "2.10", confirmed=True)
    assert res["status"] == "ok"
    assert tools.CATALOG.get("EPI-002").price == 2.10


@pytest.mark.parametrize("field,value", [("ean", "123"), ("price", "-1"), ("price", "abc"), ("category", "Jouets")])
def test_apply_fix_rejects_bad_input(field, value):
    assert tools.apply_fix("EPI-002", field, value, confirmed=True)["status"] == "error"
