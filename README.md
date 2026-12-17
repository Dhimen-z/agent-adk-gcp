# agent-adk-gcp — Agent IA « données produits » avec Google ADK, Langfuse et GCP

Agent conversationnel pour une équipe Données Produits en grande distribution : il **recherche** des produits,
**contrôle la qualité** des fiches (marque, catégorie, prix, EAN-13, Nutri-Score), **propose une catégorie**
de la nomenclature et **prépare des corrections** appliquées seulement après validation humaine (HITL).

## Stack
| Brique | Techno |
|---|---|
| Orchestration d'agent, tool calling, sessions | **Google ADK** (Agent Development Kit), Gemini |
| Outils métier typés + garde-fous | Python, Pydantic |
| Observabilité (traces LLM/outils, tokens, latence) | **Langfuse** via OpenTelemetry (OpenInference) |
| API | FastAPI (`/chat` multi-tours, `/health`) |
| Données | JSON local ou **BigQuery** (`CATALOG_BACKEND`) |
| Déploiement | Docker, **Cloud Run**, Secret Manager, Artifact Registry |
| Infra as code | **Terraform** |
| Qualité | pytest, ruff, GitHub Actions, évaluation par scénarios |

## Architecture
```
Utilisateur ─▶ FastAPI /chat ─▶ AgentRuntime (ADK Runner + sessions) ─▶ Agent Gemini
                                                   │
                  ┌───────────────┬────────────────┼──────────────────┐
           search_products   audit_product   propose_category   apply_fix (confirmation requise)
                  └───────────────┴──── Catalogue : JSON | BigQuery ──┘
                                                   │
                                     Traces OpenTelemetry ─▶ Langfuse
```

## Démarrage
```bash
python -m venv .venv && .venv/Scripts/activate        # Windows (Linux/macOS : source .venv/bin/activate)
pip install -e ".[agent,api,dev]"
cp .env.example .env                                    # GOOGLE_API_KEY (Google AI Studio), LANGFUSE_* optionnel
pytest                                                  # tests sans clé API
python -m agent_adk_gcp.cli                             # conversation interactive
uvicorn agent_adk_gcp.api:app --reload                  # API sur http://localhost:8000/docs
python -m agent_adk_gcp.eval                            # évaluation → docs/eval_results.md
```

## Déploiement GCP
```bash
PROJECT_ID=mon-projet ./scripts/deploy.sh   # Terraform (Artifact Registry, BigQuery, Secret Manager, Cloud Run) + build + chargement du catalogue
```
Les secrets (`GOOGLE_API_KEY`, `LANGFUSE_*`) se renseignent dans Secret Manager : `gcloud secrets versions add <NOM> --data-file=-`.

## Garde-fous
- Toute modification passe par `apply_fix(confirmed=False)` → récapitulatif → accord explicite → `confirmed=True`.
- Champs modifiables limités, prix strictement positif, catégories restreintes à la nomenclature.
- Requêtes hors périmètre refusées (instruction système + scénarios d'évaluation).

## Évaluation
10 scénarios (`tests/scenarios.yaml`) : bon outil appelé, SKU attendus cités, confirmation avant modification,
refus hors périmètre. Les tests unitaires couvrent les outils, l'API (runtime simulé) et le scoring.

## Feuille de route
Voir [docs/ROADMAP.md](docs/ROADMAP.md).

## Auteur
Zidane Dhimen — [github.com/Dhimen-z](https://github.com/Dhimen-z)
