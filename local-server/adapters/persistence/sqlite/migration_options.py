"""Alembic options for both databases, used by env.py.

SQLite can't alter a table in place, so autogenerate must render ops in batch mode (the
table is copied), and a migration must not import app code, so UtcDateTime is rendered as
the DateTime it wraps.
"""

from adapters.persistence.sqlite.models import UtcDateTime


def render_item(type_, obj, autogen_context):
    if type_ == "type" and isinstance(obj, UtcDateTime):
        autogen_context.imports.add("import sqlalchemy as sa")
        return "sa.DateTime(timezone=True)"
    return False


MIGRATION_OPTIONS = {"render_as_batch": True, "render_item": render_item}
