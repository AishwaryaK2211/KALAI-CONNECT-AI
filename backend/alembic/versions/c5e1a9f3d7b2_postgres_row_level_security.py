"""Enable Row Level Security on every table (PostgreSQL / Supabase only).

The KALAI backend connects as the database owner, which bypasses RLS, so the application is unaffected. Enabling RLS
with no policies means Supabase's public Data API (anon / authenticated roles, publishable key) can read or write
nothing. Their table privileges are revoked too, as a second layer. No-op on SQLite. Idempotent; data untouched.

Revision ID: c5e1a9f3d7b2
Revises: b4d8f2a6c1e3
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c5e1a9f3d7b2"
down_revision: Union[str, None] = "b4d8f2a6c1e3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    tables = [r[0] for r in bind.execute(sa.text(
        "SELECT tablename FROM pg_tables WHERE schemaname = current_schema()"))]
    roles = {r[0] for r in bind.execute(sa.text(
        "SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated')"))}
    for t in tables:
        op.execute(f'ALTER TABLE "{t}" ENABLE ROW LEVEL SECURITY')
        for role in sorted(roles):
            op.execute(f'REVOKE ALL ON TABLE "{t}" FROM {role}')


def downgrade() -> None:
    # Intentionally a no-op: disabling RLS would expose data through the Supabase Data API.
    pass
