"""folk art reference dataset table

Additive and idempotent: creates folk_art_images only if it does not exist. Touches no other table.

Revision ID: b4d8f2a6c1e3
Revises: a7c3e9d1b2f4
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b4d8f2a6c1e3"
down_revision: Union[str, None] = "a7c3e9d1b2f4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    from app.db.session import Base
    import app.db.base  # noqa: F401  (registers every model on Base.metadata)

    bind = op.get_bind()
    if "folk_art_images" not in set(sa.inspect(bind).get_table_names()):
        Base.metadata.create_all(bind=bind, tables=[Base.metadata.tables["folk_art_images"]])


def downgrade() -> None:
    # Data-preserving: never drop imported records automatically.
    pass
