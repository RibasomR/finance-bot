# Multi-currency reporting exercise

Backend practice exercise, added 3 December 2026. This is a runnable case built
around the existing Finance Bot reporting query. All people, IDs and amounts in
the exercise are synthetic.

## Task

Given transactions belonging to two users, implement a report that returns:

- income and expense totals separately for each currency;
- the number of income and expense transactions;
- only the requested user's rows;
- an optional inclusive start and end timestamp.

A USD transaction must never be added to a RUB total. A different user's
transaction must never enter the report. An empty period must return empty
currency mappings and zero counts. Do the aggregation in the database.

## Run

From the repository root, with [uv](https://docs.astral.sh/uv/):

```bash
uv run --python 3.12 --with-requirements requirements-test.txt python -m examples.reporting_exercise
```

The command creates a new SQLite database in memory, loads eight synthetic rows,
calls the application's `get_user_statistics` three times, prints the results
and closes the database. It supplies its own settings and does not read `.env`.
The bot process is never started. Telegram, Redis and an AI provider are not
needed.

## Solution and result

- [Runnable setup and synthetic records](../reporting_exercise.py)
- [Existing SQLAlchemy reporting query](../../bot/services/database.py#L614-L669)
- [Regression tests](../../tests/test_user_statistics.py)
- [Captured output](output.txt)

![Captured output from the reporting command](output.png)

Alice's full report has three income and three expense transactions. The bounded
report excludes her December income and late-January expense. Bob's report
contains only his own two transactions. The currencies stay separate throughout.

The tests execute the real models, database sessions and reporting function.
They cover two users, two currencies, both transaction types, fractional amounts,
exact inclusive boundaries, one-sided date filters and empty results.

```bash
uv run --python 3.12 --with-requirements requirements-test.txt python -m unittest discover -s tests -v
```

## Scope

This example checks the portable aggregation/filtering behavior on SQLite, which
the application already supports for development. The example uses fixed naive
UTC timestamps and small decimal amounts. It does not establish PostgreSQL
timezone behavior, concurrent write behavior, exchange rates, payment settlement
or the end-to-end Telegram flow. The report keeps currencies separate and does
not perform currency conversion.
