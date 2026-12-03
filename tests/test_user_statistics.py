"""Exercise the reporting query against real, isolated SQLAlchemy sessions."""

import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from bot.models import Category, CategoryType, Transaction, TransactionType, User
from bot.models import base
from bot.services.database import get_user_statistics


class UserStatisticsTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Override the configuration boundary, not the database or SQL query.
        # No .env file, Telegram token, Redis or external database is used.
        settings_patch = patch.object(
            base,
            "get_settings",
            return_value=SimpleNamespace(database_url="sqlite+aiosqlite:///:memory:"),
        )
        settings_patch.start()
        self.addCleanup(settings_patch.stop)
        globals_patch = patch.multiple(base, engine=None, async_session_maker=None)
        globals_patch.start()
        self.addCleanup(globals_patch.stop)
        base.init_db()
        self.addAsyncCleanup(base.close_db)
        await base.create_tables()

        async with base.get_session() as session:
            alice = User(telegram_id=101, first_name="Alice")
            bob = User(telegram_id=202, first_name="Bob")
            income = Category(
                name="Income", type=CategoryType.INCOME, is_default=True
            )
            expense = Category(
                name="Expense", type=CategoryType.EXPENSE, is_default=True
            )
            session.add_all([alice, bob, income, expense])
            await session.flush()
            self.alice_id = alice.id
            self.bob_id = bob.id
            self.category_ids = {
                TransactionType.INCOME: income.id,
                TransactionType.EXPENSE: expense.id,
            }

    async def add_transactions(self, rows):
        async with base.get_session() as session:
            for user_id, kind, amount, currency, created_at in rows:
                session.add(
                    Transaction(
                        user_id=user_id,
                        type=kind,
                        amount=Decimal(amount),
                        currency=currency,
                        category_id=self.category_ids[kind],
                        created_at=created_at,
                    )
                )

    async def test_groups_income_and_expenses_by_currency_and_user(self):
        day = datetime(2026, 1, 5, 12)
        income, expense = TransactionType.INCOME, TransactionType.EXPENSE
        await self.add_transactions(
            [
                (self.alice_id, income, "100.10", "RUB", day),
                (self.alice_id, income, "25.20", "RUB", day),
                (self.alice_id, income, "7.50", "USD", day),
                (self.alice_id, expense, "20.00", "RUB", day),
                (self.alice_id, expense, "1.10", "USD", day),
                (self.alice_id, expense, "2.20", "USD", day),
                (self.bob_id, income, "900.00", "RUB", day),
                (self.bob_id, expense, "800.00", "USD", day),
            ]
        )

        self.assertEqual(
            await get_user_statistics(self.alice_id),
            {
                "income_by_currency": {"RUB": Decimal("125.30"), "USD": Decimal("7.50")},
                "expense_by_currency": {"RUB": Decimal("20.00"), "USD": Decimal("3.30")},
                "income_count": 3,
                "expense_count": 3,
            },
        )
        self.assertEqual(
            await get_user_statistics(self.bob_id),
            {
                "income_by_currency": {"RUB": Decimal("900.00")},
                "expense_by_currency": {"USD": Decimal("800.00")},
                "income_count": 1,
                "expense_count": 1,
            },
        )

    async def test_date_filters_include_exact_boundaries(self):
        start = datetime(2026, 1, 3)
        end = datetime(2026, 1, 7)
        income, expense = TransactionType.INCOME, TransactionType.EXPENSE
        await self.add_transactions(
            [
                (self.alice_id, income, "100.00", "USD", start - timedelta(microseconds=1)),
                (self.alice_id, income, "1.00", "USD", start),
                (self.alice_id, expense, "3.00", "RUB", start + timedelta(days=1)),
                (self.alice_id, income, "5.00", "USD", end),
                (self.alice_id, expense, "200.00", "RUB", end + timedelta(microseconds=1)),
            ]
        )

        cases = [
            ({"start_date": start, "end_date": end}, "6.00", "3.00", 2, 1),
            ({"start_date": start}, "6.00", "203.00", 2, 2),
            ({"end_date": end}, "106.00", "3.00", 3, 1),
        ]
        for filters, income_total, expense_total, income_count, expense_count in cases:
            with self.subTest(filters=filters):
                self.assertEqual(
                    await get_user_statistics(self.alice_id, **filters),
                    {
                        "income_by_currency": {"USD": Decimal(income_total)},
                        "expense_by_currency": {"RUB": Decimal(expense_total)},
                        "income_count": income_count,
                        "expense_count": expense_count,
                    },
                )

    async def test_empty_user_or_period_returns_empty_totals(self):
        day = datetime(2026, 1, 5)
        await self.add_transactions(
            [(self.bob_id, TransactionType.INCOME, "42.00", "USD", day)]
        )
        for user_id, filters in [
            (self.alice_id, {}),
            (self.bob_id, {"end_date": day - timedelta(microseconds=1)}),
        ]:
            with self.subTest(user_id=user_id, filters=filters):
                self.assertEqual(
                    await get_user_statistics(user_id, **filters),
                    {
                        "income_by_currency": {},
                        "expense_by_currency": {},
                        "income_count": 0,
                        "expense_count": 0,
                    },
                )


if __name__ == "__main__":
    unittest.main()
