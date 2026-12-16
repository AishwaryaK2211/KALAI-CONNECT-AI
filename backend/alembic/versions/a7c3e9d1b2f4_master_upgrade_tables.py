"""master upgrade: trust passport, pricing, simulations, rescue, assistants, stories, maps, acknowledgements

Additive and idempotent: creates only missing tables/columns, so it is safe on databases where the
app's startup create_all() already created some of these tables. Never drops existing data.

Revision ID: a7c3e9d1b2f4
Revises: 5910fe5512c7
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a7c3e9d1b2f4"
down_revision: Union[str, None] = "5910fe5512c7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NEW_TABLES = [
    "trust_passports", "market_price_observations", "pricing_calculations", "whatif_simulations",
    "cancelled_order_rescues", "assistant_conversations", "assistant_messages", "craft_stories",
    "user_locations", "order_acknowledgements", "allocation_negotiations", "artisan_achievements",
]


def upgrade() -> None:
    from app.db.session import Base
    import app.db.base  # noqa: F401  (registers every model on Base.metadata)

    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing = set(insp.get_table_names())
    to_create = [Base.metadata.tables[t] for t in NEW_TABLES if t not in existing]
    if to_create:
        Base.metadata.create_all(bind=bind, tables=to_create)

    if "order_acknowledgements" in existing:
        cols = {c["name"] for c in insp.get_columns("order_acknowledgements")}
        if "allocation_id" not in cols:
            with op.batch_alter_table("order_acknowledgements") as b:
                b.add_column(sa.Column("allocation_id", sa.Integer(), nullable=True))


def downgrade() -> None:
    insp = sa.inspect(op.get_bind())
    existing = set(insp.get_table_names())
    for t in reversed(NEW_TABLES):
        if t in existing:
            op.drop_table(t)
