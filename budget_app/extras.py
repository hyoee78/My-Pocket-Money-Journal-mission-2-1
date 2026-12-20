from calendar import monthrange
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from .models import Transaction, validate_date
from .storage import JournalStore, read_rows, write_rows


def backup(store: JournalStore) -> Path:
    root = store.transactions.parent
    target = root / datetime.now().strftime("backup-%Y%m%d-%H%M%S-%f.zip")
    with ZipFile(target, "x", compression=ZIP_DEFLATED) as archive:
        for path in (store.transactions, store.categories, store.budgets, store.rules):
            if path.exists():
                archive.write(path, path.name)
    return target


def register(store: JournalStore, item: Transaction) -> None:
    if item.category not in store.load_categories():
        raise ValueError("카테고리를 확인하세요.")
    rules = list(read_rows(store.rules)) if store.rules.exists() else []
    rules.append(asdict(item))
    write_rows(store.rules, rules)


def generate(store: JournalStore, month: str) -> int:
    validate_date(month + "-01")
    if not store.rules.exists():
        return 0
    last = monthrange(int(month[:4]), int(month[5:]))[1]
    pending = {}
    for rule in read_rows(store.rules):
        if rule["date"][:7] > month:
            continue
        day = min(last, int(rule["date"][-2:]))
        key = rule["id"] + "-" + month
        rule.update(id=key, date=f"{month}-{day:02d}", tags=tuple(rule["tags"]))
        pending[key] = Transaction(**rule)
    for item in store.entries():
        pending.pop(item.id, None)
    if pending:
        store.merge_new(list(pending.values()))
    return len(pending)
