"""Add supplier credit balances and payment history.

Revision ID: 20261201_10
Revises: 20261129_09
"""
from alembic import op

revision = "20261201_10"
down_revision = "20261129_09"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE expenses ADD COLUMN IF NOT EXISTS amount_paid NUMERIC(14,2) NOT NULL DEFAULT 0")
    op.execute("UPDATE expenses SET amount_paid=amount WHERE payment_status='paid' AND amount_paid=0")
    op.execute("""CREATE TABLE IF NOT EXISTS supplier_payments (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        expense_id UUID NOT NULL REFERENCES expenses(id),
        amount NUMERIC(14,2) NOT NULL CHECK (amount > 0),
        payment_method VARCHAR(24) NOT NULL CHECK (payment_method IN ('cash','qr')),
        payment_date DATE NOT NULL DEFAULT CURRENT_DATE,
        reference VARCHAR(255),
        notes TEXT,
        created_by UUID NOT NULL REFERENCES users(id),
        created_at TIMESTAMP NOT NULL DEFAULT NOW()
    )""")
    op.execute("CREATE INDEX IF NOT EXISTS ix_supplier_payments_expense_date ON supplier_payments(expense_id,payment_date DESC)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_expenses_supplier_status ON expenses(supplier_id,payment_status,expense_date DESC)")


def downgrade() -> None:
    # Preserve supplier payment history; this migration is intentionally non-destructive.
    pass
