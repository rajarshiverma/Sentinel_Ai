from app.domain import JournalEntry


def journal_balanced(entries: list[JournalEntry]) -> bool:
    return bool(entries) and sum(item.debit_paise for item in entries) == sum(
        item.credit_paise for item in entries
    )
