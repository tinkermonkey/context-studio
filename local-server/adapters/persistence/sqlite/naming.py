"""Constraint naming convention shared by both databases' metadata.

SQLite can only drop or alter a constraint that has a name (in batch mode), and autogenerate
renders the drop by that name. Without a convention it writes `None`, which fails.
"""

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}
