import re
from collections import Counter
from collections.abc import Iterator
from dataclasses import replace

from .models import Transaction, validate_date
from .storage import JournalStore, read_rows


def tags(value: str) -> tuple[str, ...]:
    return tuple(t.strip() for t in value.split(",") if t.strip())


def update(store: JournalStore, key: str, changes: dict) -> None:
    if not changes:
        raise ValueError("수정할 항목을 지정하세요.")
    old = next((t for t in store.entries() if t.id == key), None)
    if old is None:
        raise ValueError("없는 데이터입니다. ID를 확인하세요.")
    store.save(replace(old, **changes), update=True)


def category(store: JournalStore, action: str, name: str) -> None:
    names = store.load_categories()
    if action == "add":
        if not re.fullmatch("[a-z][a-z0-9_]*", name) or name in names:
            raise ValueError("중복되지 않은 영문 소문자 이름을 쓰세요. 숫자와 _도 허용합니다.")
        names[name] = name
    else:
        if name not in names:
            raise ValueError("없는 카테고리입니다.")
        if len(names) == 1:
            raise ValueError("카테고리를 한 개 이상 남겨 주세요.")
        if any(t.category == name for t in store.entries()):
            raise ValueError("거래에서 사용 중인 카테고리입니다.")
        if store.rules.exists() and any(r["category"] == name for r in read_rows(store.rules)):
            raise ValueError("반복 내역에서 사용 중입니다.")
        del names[name]
    store.save_categories(names)


def search(store: JournalStore, start: str = "", end: str = "", month: str = "",
           category: str = "", kind: str = "", q: str = "", tag: str = "") -> Iterator[Transaction]:
    if month:
        validate_date(month + "-01")
    for bound in (start, end):
        if bound:
            validate_date(bound)
    if start and end and start > end:
        raise ValueError("시작일이 종료일보다 늦습니다.")
    if category and category not in store.load_categories():
        raise ValueError("등록되지 않은 카테고리입니다.")
    for t in store.entries():
        if start and t.date < start:
            break
        if end and t.date > end:
            continue
        if month and t.date[:7] != month:
            continue
        if category and category != t.category or kind and kind != t.type:
            continue
        if q.casefold() not in t.memo.casefold() or tag and tag not in t.tags:
            continue
        yield t


def summary(store: JournalStore, month: str, top: int) -> None:
    budget = store.get_budget(month)
    income = 0
    costs = Counter()
    for t in search(store, month=month):
        if t.type == "income":
            income += t.amount
        else:
            costs[t.category] += t.amount
    spent = sum(costs.values())
    if not income and not spent:
        print("데이터 없음")
    print(f"총 수입 {income}원 | 총 지출 {spent}원 | 잔액 {income - spent}원")
    if budget:
        status = "경고! 예산 초과" if spent > budget else "예산 이내"
        print(f"예산 {budget}원 (사용률 {spent / budget:.1%}) {status}")
    print(f"지출 TOP {top}")
    for rank, (name, total) in enumerate(costs.most_common(top), 1):
        print(f"{rank}) {name} {total}원")
