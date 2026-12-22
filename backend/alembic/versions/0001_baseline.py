"""Baseline schema. Later changes get their own revisions."""

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The application applies the model before Alembic stamps this revision.
    # Keeping the DDL out of this transaction avoids a SQLite writer deadlock.
    pass


def downgrade() -> None:
    raise RuntimeError("The baseline schema is not downgraded automatically.")
