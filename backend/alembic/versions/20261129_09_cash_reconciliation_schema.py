"""Move payment reconciliation schema changes out of request handlers.

Revision ID: 20261129_09
Revises: 20261124_08
"""
from alembic import op

revision = "20261129_09"
down_revision = "20261124_08"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE balance_transactions ADD COLUMN IF NOT EXISTS "
        "method VARCHAR(24) NOT NULL DEFAULT 'legacy_unclassified'"
    )
    op.execute("ALTER TABLE cash_drawer_entries ALTER COLUMN shift_id DROP NOT NULL")
    op.execute("""CREATE TABLE IF NOT EXISTS cash_payment_links (
        payment_id UUID PRIMARY KEY REFERENCES payments(id) ON DELETE CASCADE,
        drawer_entry_id UUID NOT NULL UNIQUE REFERENCES cash_drawer_entries(id) ON DELETE CASCADE,
        linked_by UUID REFERENCES users(id),
        linked_at TIMESTAMP NOT NULL DEFAULT NOW(),
        source VARCHAR(24) NOT NULL DEFAULT 'automatic'
    )""")
    op.execute("CREATE INDEX IF NOT EXISTS ix_cash_payment_links_drawer_entry ON cash_payment_links(drawer_entry_id)")
    op.execute("""CREATE TABLE IF NOT EXISTS daily_savings (
        id BIGSERIAL PRIMARY KEY,
        shift_id UUID REFERENCES cash_drawer_shifts(id),
        amount NUMERIC(12,2) NOT NULL CHECK (amount > 0),
        notes TEXT,
        created_by UUID NOT NULL REFERENCES users(id),
        created_at TIMESTAMP NOT NULL DEFAULT NOW()
    )""")
    op.execute("CREATE INDEX IF NOT EXISTS ix_daily_savings_created_at ON daily_savings(created_at DESC)")
    op.execute("""CREATE TABLE IF NOT EXISTS cash_repayment_links (
        transaction_id UUID PRIMARY KEY REFERENCES balance_transactions(id) ON DELETE CASCADE,
        drawer_entry_id UUID NOT NULL UNIQUE REFERENCES cash_drawer_entries(id) ON DELETE CASCADE,
        linked_by UUID REFERENCES users(id),
        linked_at TIMESTAMP NOT NULL DEFAULT NOW()
    )""")
    op.execute("""CREATE TABLE IF NOT EXISTS cash_refund_links (
        refund_id UUID PRIMARY KEY REFERENCES bill_refunds(id) ON DELETE CASCADE,
        drawer_entry_id UUID NOT NULL UNIQUE REFERENCES cash_drawer_entries(id) ON DELETE CASCADE,
        linked_by UUID REFERENCES users(id),
        linked_at TIMESTAMP NOT NULL DEFAULT NOW()
    )""")


def downgrade() -> None:
    # Retain reconciliation mappings and tender metadata; dropping them would
    # discard operational reconciliation history.
    pass
