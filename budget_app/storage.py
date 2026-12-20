"""한 번에 한 프로그램에서 사용하는 JSONL 저장소."""
import json
from heapq import merge
import os
from collections.abc import Iterable, Iterator
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile

from .models import DEFAULT_CATEGORIES, Transaction, validate_amount, validate_date


def read_rows(path: Path) -> Iterator[dict]:
    """파일을 한 줄씩 읽어 요청받은 만큼만 반환한다."""
    with path.open(encoding="utf-8") as source:
        for number, line in enumerate(source, 1):
            try:
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError
            except ValueError:
                raise ValueError(f"{path.name} {number}행의 JSON을 확인하세요.") from None
            yield row


def write_rows(path: Path, rows: Iterable[dict]) -> None:
    """모든 행을 기록하고 파일을 닫은 뒤에만 원본과 교체한다."""
    temp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                              delete=False, suffix=".tmp")
    try:
        with temp:
            for row in rows:
                temp.write(json.dumps(row, ensure_ascii=False) + "\n")
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


class JournalStore:
    def __init__(self, directory: str | Path = "data") -> None:
        root = Path(directory)
        root.mkdir(parents=True, exist_ok=True)
        self.transactions = root / "transactions.jsonl"
        self.categories = root / "categories.jsonl"
        self.rules = root / "recurring.jsonl"
        self.budgets = root / "budgets.jsonl"
        for path in (self.transactions, self.budgets):
            if not path.exists():
                path.touch()
        if not self.categories.exists() or self.categories.stat().st_size == 0:
            self.save_categories(DEFAULT_CATEGORIES)

    def load_categories(self) -> dict[str, str]:
        return {row["name"]: row["label"] for row in read_rows(self.categories)}

    def save_categories(self, names: dict[str, str]) -> None:
        write_rows(self.categories, ({"name": key, "label": label}
                                     for key, label in names.items()))

    def get_budget(self, month: str) -> int | None:
        validate_date(month + "-01")
        for row in read_rows(self.budgets):
            if row["month"] == month:
                return row["amount"]
        return None

    def set_budget(self, month: str, amount: int) -> None:
        validate_date(month + "-01")
        validate_amount(amount)

        def revised() -> Iterator[dict]:
            yield {"month": month, "amount": amount}
            for row in read_rows(self.budgets):
                if row["month"] != month:
                    yield row

        write_rows(self.budgets, revised())

    def entries(self) -> Iterator[Transaction]:
        for number, row in enumerate(read_rows(self.transactions), 1):
            try:
                if not isinstance(row.get("id"), str) or not row["id"].strip():
                    raise ValueError("거래 ID가 필요합니다.")
                tags = row.get("tags", [])
                if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
                    raise ValueError("태그 목록을 확인하세요.")
                row["tags"] = tuple(tags)
                yield Transaction(**row)
            except (TypeError, ValueError, AttributeError) as error:
                raise ValueError(f"transactions.jsonl {number}행 확인 필요: {error}") from None

    def save(self, entry: Transaction, *, update: bool = False) -> None:
        if entry.category not in self.load_categories():
            raise ValueError("등록된 카테고리를 선택하세요.")
        if not entry.id.strip():
            raise ValueError("거래 ID가 필요합니다.")
        self._rewrite(entry.id, entry, update)

    def delete(self, entry_id: str) -> None:
        self._rewrite(entry_id, None, True)

    def _rewrite(self, entry_id: str, entry: Transaction | None, must_exist: bool) -> None:
        """기존 행을 건너뛰고 새 행은 날짜순 위치에 한 번만 넣는다."""
        def revised() -> Iterator[dict]:
            found = False
            inserted = False
            for old in self.entries():
                if old.id == entry_id:
                    if found or not must_exist:
                        raise ValueError("중복된 거래 ID입니다.")
                    found = True
                    continue
                if entry and not inserted and entry.date >= old.date:
                    yield asdict(entry)
                    inserted = True
                yield asdict(old)
            if must_exist and not found:
                raise ValueError("없는 데이터입니다. 거래 ID를 확인하세요.")
            if entry and not inserted:
                yield asdict(entry)

        write_rows(self.transactions, revised())

    def merge_new(self, incoming: list[Transaction]) -> None:
        """새 ID가 부여된 일괄 거래를 기존 파일에 한 번에 합친다."""
        incoming.sort(key=lambda t: t.date, reverse=True)
        combined = merge(incoming, self.entries(), key=lambda t: t.date, reverse=True)
        write_rows(self.transactions, (asdict(t) for t in combined))
