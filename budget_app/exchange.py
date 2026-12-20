import csv
from pathlib import Path

from .models import Transaction
from .service import search, tags
from .storage import JournalStore

FIELDS = ("date", "type", "category", "amount", "memo", "tags")


def import_csv(store: JournalStore, path: Path) -> int:
    names = store.load_categories()
    incoming = []
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        headers = reader.fieldnames or []
        if (not set(FIELDS[:4]) <= set(headers) or set(headers) - set(FIELDS)
                or len(headers) != len(set(headers))):
            raise ValueError("CSV 헤더를 확인하세요. " + ",".join(FIELDS))
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("열 개수를 확인하세요.")
                if row["category"] not in names:
                    raise ValueError("등록되지 않은 카테고리입니다.")
                row["amount"] = int(row["amount"])
                row["tags"] = tags(row.get("tags", ""))
                incoming.append(Transaction(**row))
            except ValueError as error:
                raise ValueError(f"CSV {reader.line_num}행 오류: {error}") from None
    if incoming:
        store.merge_new(incoming)
    return len(incoming)


def export_csv(store: JournalStore, path: Path, month: str, start: str, end: str) -> int:
    if not (month and not (start or end) or not month and start and end):
        raise ValueError("-month 또는 -from과 -to 한 쌍을 지정하세요.")
    rows = search(store, start, end, month)
    count = 0
    # 기존 파일을 덮어쓰지 않는다.
    with path.open("x", encoding="utf-8", newline="") as file:
        try:
            writer = csv.writer(file)
            writer.writerow(FIELDS)
            for t in rows:
                writer.writerow([t.date, t.type, t.category, t.amount, t.memo, ",".join(t.tags)])
                count += 1
            file.flush()
        except BaseException:
            file.close()
            path.unlink(missing_ok=True)
            raise
    return count
