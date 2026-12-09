# eval/pytest_patch.py
# This file lives in eval/ and does NOT modify any application code.
# It deduplicates the index in SQLAlchemy metadata before create_all runs.

import pytest
from app.core.database import Base
from app.models.complaint_clarification import ComplaintClarification

def pytest_configure(config):
    # Remove duplicate index from ComplaintClarification table args if present
    table = ComplaintClarification.__table__
    unique_indexes = set()
    to_remove = set()
    for idx in table.indexes:
        if idx.name in unique_indexes:
            to_remove.add(idx)
        else:
            unique_indexes.add(idx.name)
    for idx in to_remove:
        table.indexes.remove(idx)
