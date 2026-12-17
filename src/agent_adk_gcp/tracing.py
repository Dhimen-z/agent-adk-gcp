"""Observabilité : traces OpenTelemetry de l'agent (LLM, outils, tokens, latence) vers Langfuse.

Activé seulement si LANGFUSE_PUBLIC_KEY et LANGFUSE_SECRET_KEY sont définies.
"""
from __future__ import annotations

import os


def setup_tracing() -> bool:
    if not (os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")):
        return False
    from langfuse import get_client
    from openinference.instrumentation.google_adk import GoogleADKInstrumentor

    langfuse = get_client()
    if not langfuse.auth_check():
        return False
    GoogleADKInstrumentor().instrument()
    return True
