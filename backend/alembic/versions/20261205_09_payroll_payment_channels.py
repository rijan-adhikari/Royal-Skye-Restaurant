"""Track payroll payments by cash drawer and restaurant QR source.

Revision ID: 20261205_09
Revises: 20261124_08
"""
from alembic import op

revision = "20261205_09"
down_revision = "20261124_08"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE IF NOT EXISTS payroll_payments (
        id BIGSERIAL PRIMARY KEY,
        payroll_id UUID NOT NULL REFERENCES payroll_entries(id) ON DELETE CASCADE,
        amount NUMERIC(12,2) NOT NULL CHECK (amount > 0),
        payment_date DATE NOT NULL DEFAULT CURRENT_DATE,
        notes TEXT,
        created_by UUID NOT NULL REFERENCES users(id),
        created_at TIMESTAMP NOT NULL DEFAULT NOW()
    )""")
    # Keep pre-existing generic payment rows intact; do not guess their source.
    op.execute("ALTER TABLE payroll_payments ADD COLUMN IF NOT EXISTS cash_amount NUMERIC(12,2) NOT NULL DEFAULT 0")
    op.execute("ALTER TABLE payroll_payments ADD COLUMN IF NOT EXISTS qr_amount NUMERIC(12,2) NOT NULL DEFAULT 0")
    op.execute("ALTER TABLE payroll_payments ADD COLUMN IF NOT EXISTS payment_method VARCHAR(24) NOT NULL DEFAULT 'legacy_unclassified'")
    op.execute("CREATE INDEX IF NOT EXISTS ix_payroll_payments_payroll_date ON payroll_payments(payroll_id,payment_date DESC)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_payroll_payments_payroll_date")
    op.execute("ALTER TABLE payroll_payments DROP COLUMN IF EXISTS payment_method")
    op.execute("ALTER TABLE payroll_payments DROP COLUMN IF EXISTS qr_amount")
    op.execute("ALTER TABLE payroll_payments DROP COLUMN IF EXISTS cash_amount")
