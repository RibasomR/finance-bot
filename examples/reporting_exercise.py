"""Run the reporting exercise with synthetic rows and the application's query."""

import asyncio
from datetime import datetime
from decimal import Decimal

from config import config
from bot.models import Category, CategoryType, Transaction, TransactionType, User, base
from bot.services.database import get_user_statistics


async def main():
    # Use the normal configuration and database initialization paths, with an
    # in-memory database and an unused placeholder for the Telegram setting.
    config.settings = config.Settings(
        _env_file=None,
        BOT_TOKEN="unused-reporting-exercise",
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
    )
    base.init_db()
    try:
        await base.create_tables()
        async with base.get_session() as session:
            alice = User(telegram_id=101, first_name="Alice")
            bob = User(telegram_id=202, first_name="Bob")
            income = Category(name="Income", type=CategoryType.INCOME)
            expense = Category(name="Expense", type=CategoryType.EXPENSE)
            session.add_all([alice, bob, income, expense])
            await session.flush()
            rows = [
                (alice.id, income, "1000.00", "RUB", "2025-12-31"),
                (alice.id, income, "15000.00", "RUB", "2026-01-10"),
                (alice.id, income, "100.00", "USD", "2026-01-10"),
                (alice.id, expense, "2500.00", "RUB", "2026-01-12"),
                (alice.id, expense, "20.00", "USD", "2026-01-12"),
                (alice.id, expense, "500.00", "RUB", "2026-01-31"),
                (bob.id, income, "999.00", "USD", "2026-01-13"),
                (bob.id, expense, "3.00", "RUB", "2026-01-13"),
            ]
            for user_id, category, amount, currency, date in rows:
                session.add(
                    Transaction(
                        user_id=user_id,
                        type=TransactionType(category.type.value),
                        amount=Decimal(amount),
                        currency=currency,
                        category_id=category.id,
                        created_at=datetime.fromisoformat(date),
                    )
                )

        reports = [
            ("Alice | all dates", await get_user_statistics(alice.id)),
            ("Bob | all dates", await get_user_statistics(bob.id)),
            (
                "Alice | 2026-01-01 through 2026-01-20",
                await get_user_statistics(
                    alice.id,
                    start_date=datetime(2026, 1, 1),
                    end_date=datetime(2026, 1, 20),
                ),
            ),
        ]
        for index, (label, stats) in enumerate(reports):
            if index:
                print()
            print(label)
            for kind in ("income", "expense"):
                totals = ", ".join(
                    f"{amount:.2f} {currency}"
                    for currency, amount in sorted(stats[f"{kind}_by_currency"].items())
                )
                print(f"  {kind}: {totals} | transactions: {stats[f'{kind}_count']}")
    finally:
        await base.close_db()


if __name__ == "__main__":
    asyncio.run(main())
