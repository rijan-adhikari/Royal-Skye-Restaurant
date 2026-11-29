from unittest import TestCase
from unittest.mock import MagicMock, patch

from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.main import health
from app.models import BalanceTransaction


class HealthCheckTests(TestCase):
    @patch("app.main.engine.connect")
    def test_health_reports_database_ready_when_select_succeeds(self, connect):
        connection = MagicMock()
        connect.return_value.__enter__.return_value = connection

        self.assertEqual(health(), {"status": "ok", "database": "ok"})
        connection.execute.assert_called_once()

    @patch("app.main.engine.connect")
    def test_health_returns_503_when_database_is_unavailable(self, connect):
        connect.side_effect = SQLAlchemyError("database unavailable")

        with self.assertRaises(HTTPException) as raised:
            health()

        self.assertEqual(raised.exception.status_code, 503)
        self.assertEqual(raised.exception.detail, "Database unavailable")

    def test_credit_repayment_model_accepts_tender_method(self):
        transaction = BalanceTransaction(
            customer_balance_id="00000000-0000-0000-0000-000000000001",
            amount=10,
            method="qr",
            received_by="00000000-0000-0000-0000-000000000002",
        )
        self.assertEqual(transaction.method, "qr")
