"""Backward-compatible model imports.

New code should import models from ``database.models``.
"""
from database.models import *  # noqa: F401,F403
