import unittest
from decimal import Decimal

from app.billing_math import calculate_bill, group_bill_items, money


class BillingMathTests(unittest.TestCase):
    def test_discount_is_applied_before_tax_and_service_charge(self):
        totals = calculate_bill(
            Decimal("1000.00"), Decimal("10"),
            True, Decimal("13"), True, Decimal("10"),
        )
        self.assertEqual(totals["subtotal"], Decimal("1000.00"))
        self.assertEqual(totals["discount_amount"], Decimal("100.00"))
        self.assertEqual(totals["taxable_subtotal"], Decimal("900.00"))
        self.assertEqual(totals["tax_amount"], Decimal("117.00"))
        self.assertEqual(totals["service_charge_amount"], Decimal("90.00"))
        self.assertEqual(totals["grand_total"], Decimal("1107.00"))

    def test_fixed_amount_discount_is_applied_before_tax(self):
        totals = calculate_bill(
            Decimal("1000.00"), Decimal("0"),
            True, Decimal("13"), False, Decimal("0"),
            Decimal("150.00"),
        )
        self.assertEqual(totals["discount_amount"], Decimal("150.00"))
        self.assertEqual(totals["taxable_subtotal"], Decimal("850.00"))
        self.assertEqual(totals["tax_amount"], Decimal("110.50"))
        self.assertEqual(totals["grand_total"], Decimal("960.50"))

    def test_percentage_and_fixed_discounts_can_be_combined(self):
        totals = calculate_bill(
            Decimal("1000.00"), Decimal("10"),
            True, Decimal("13"), True, Decimal("10"),
            Decimal("50.00"),
        )
        self.assertEqual(totals["discount_amount"], Decimal("150.00"))
        self.assertEqual(totals["taxable_subtotal"], Decimal("850.00"))
        self.assertEqual(totals["tax_amount"], Decimal("110.50"))
        self.assertEqual(totals["service_charge_amount"], Decimal("85.00"))
        self.assertEqual(totals["grand_total"], Decimal("1045.50"))

    def test_discount_cannot_exceed_subtotal(self):
        with self.assertRaises(Exception):
            calculate_bill(
                Decimal("100.00"), Decimal("10"),
                True, Decimal("13"), False, Decimal("0"),
                Decimal("91.00"),
            )

    def test_repeated_menu_items_are_combined_for_receipt(self):
        items = group_bill_items([
            {"menu_item_id": "beer-1", "name": "Gorkha Beer", "quantity": 2, "unit_price": "350.00", "total": "700.00"},
            {"menu_item_id": "beer-1", "name": "Gorkha Beer", "quantity": 1, "unit_price": "350.00", "total": "350.00"},
            {"menu_item_id": "beer-2", "name": "Tuborg Beer", "quantity": 1, "unit_price": "400.00", "total": "400.00"},
        ])
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["name"], "Gorkha Beer")
        self.assertEqual(items[0]["quantity"], 3)
        self.assertEqual(items[0]["total"], "1050.00")
        self.assertEqual(items[1]["name"], "Tuborg Beer")
        self.assertEqual(items[1]["quantity"], 1)

    def test_same_menu_item_at_different_prices_stays_separate(self):
        items = group_bill_items([
            {"menu_item_id": "beer-1", "name": "Gorkha Beer", "quantity": 1, "unit_price": "350.00", "total": "350.00"},
            {"menu_item_id": "beer-1", "name": "Gorkha Beer", "quantity": 1, "unit_price": "375.00", "total": "375.00"},
        ])
        self.assertEqual(len(items), 2)

    def test_four_repeated_orders_of_two_shikhar_ice_display_as_eight(self):
        items = group_bill_items([
            {"menu_item_id": "shikhar-ice", "name": "Shikhar Ice", "quantity": 2,
             "unit_price": "300.00", "total": "600.00"},
            {"menu_item_id": "shikhar-ice", "name": "Shikhar Ice", "quantity": 2,
             "unit_price": "300.00", "total": "600.00"},
            {"menu_item_id": "shikhar-ice", "name": "Shikhar Ice", "quantity": 2,
             "unit_price": "300.00", "total": "600.00"},
            {"menu_item_id": "shikhar-ice", "name": "Shikhar Ice", "quantity": 2,
             "unit_price": "300.00", "total": "600.00"},
        ])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["quantity"], 8)
        self.assertEqual(items[0]["total"], "2400.00")

    def test_full_discount_produces_zero_total(self):
        totals = calculate_bill(
            Decimal("500.00"), Decimal("100"),
            True, Decimal("13"), True, Decimal("10"),
        )
        self.assertEqual(totals["grand_total"], Decimal("0.00"))

    def test_disabled_tax_and_service_charge(self):
        totals = calculate_bill(
            Decimal("125.50"), Decimal("0"),
            False, Decimal("13"), False, Decimal("10"),
        )
        self.assertEqual(totals["tax_amount"], Decimal("0.00"))
        self.assertEqual(totals["service_charge_amount"], Decimal("0.00"))
        self.assertEqual(totals["grand_total"], Decimal("125.50"))

    def test_currency_rounding_uses_half_up(self):
        self.assertEqual(money(Decimal("1.005")), Decimal("1.01"))


if __name__ == "__main__":
    unittest.main()
