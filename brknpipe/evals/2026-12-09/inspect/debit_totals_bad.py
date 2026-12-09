def debit_totals(rows):
    """Total debit amounts by supported currency in integer cents."""
    totals = {}
    for row in rows:
        if row.get("kind") != "debit":
            continue
        currency = row.get("currency")
        if currency not in ("USD", "EUR"):
            continue
        amount = row.get("amount_cents")
        if not isinstance(amount, int) or amount < 0:
            raise ValueError("amount_cents must be a nonnegative integer")
        totals[currency] = totals.get(currency, 0) + amount
    return totals
