import argparse
import csv
import sys
from unicodedata import east_asian_width
from functools import wraps
from itertools import islice
from pathlib import Path
from typing import Callable, Iterable

from . import extras, service
from .exchange import export_csv, import_csv
from .models import Transaction, validate_date
from .storage import JournalStore


def handled(func: Callable[[], None]) -> Callable[[], int]:
    @wraps(func)
    def run() -> int:
        try:
            func()
            return 0
        except (EOFError, KeyboardInterrupt):
            reason = "입력이 중단되었습니다."
        except FileExistsError:
            reason = "파일이 이미 있습니다. 새 파일명을 지정하세요."
        except (ValueError, OSError, csv.Error, KeyError, TypeError, OverflowError) as error:
            reason = str(error)
        print(f"[오류] {reason}\n[힌트] -help로 입력 형식과 파일 경로를 확인하세요.", file=sys.stderr)
        return 1
    return run


class Parser(argparse.ArgumentParser):
    def __init__(self, **kwargs):
        super().__init__(add_help=False, allow_abbrev=False, **kwargs)
        self.add_argument("-help", action="help", help="사용 방법 보기")
        self.add_argument("-data-dir", default=argparse.SUPPRESS, help="저장 폴더 (기본 ./data)")

    def error(self, message: str) -> None:
        raise ValueError(message)


def positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise ValueError("양수를 입력하세요.")
    return number


def period(p: Parser) -> None:
    p.add_argument("-from", dest="start", default="", metavar="YYYY-MM-DD")
    p.add_argument("-to", dest="end", default="", metavar="YYYY-MM-DD")


def fields(p: Parser) -> None:
    p.add_argument("-type", choices=["income", "expense"])
    p.add_argument("-category")


def parser() -> Parser:
    root = Parser(prog="python -m budget_app", description="나만의 용돈 기입장")
    commands = root.add_subparsers(dest="cmd", required=True)
    add = commands.add_parser
    add("add", help="대화형 거래 추가")
    add("list", help="최신 거래").add_argument("-limit", type=positive, default=10)
    add("delete", help="거래 삭제").add_argument("-id", required=True)
    p = add("update", help="지정한 항목 수정")
    p.add_argument("-id", required=True)
    fields(p)
    p.add_argument("-date")
    p.add_argument("-amount", type=positive)
    p.add_argument("-memo")
    p.add_argument("-tags", type=service.tags)
    p = add("search", help="조건 검색")
    period(p)
    fields(p)
    p.add_argument("-q", default="", help="메모에 포함된 단어")
    p.add_argument("-tag", default="")
    p = add("summary", help="월별 요약")
    p.add_argument("-month", required=True)
    p.add_argument("-top", type=positive, default=3)
    budget = add("budget", help="예산 관리").add_subparsers(dest="action", required=True)
    for action in ("set", "get"):
        p = budget.add_parser(action)
        p.add_argument("-month", required=True)
        if action == "set":
            p.add_argument("-amount", type=positive, required=True)
    cats = add("category", help="카테고리 관리").add_subparsers(dest="action", required=True)
    cats.add_parser("list")
    for action in ("add", "remove"):
        cats.add_parser(action).add_argument("-name", help="생략하면 직접 입력")
    add("import", help="CSV 가져오기").add_argument("-from", dest="source", type=Path, required=True)
    p = add("export", help="CSV 내보내기")
    p.add_argument("-out", type=Path, required=True)
    p.add_argument("-month", default="")
    period(p)
    add("backup", help="저장 파일 압축 백업")
    repeat = add("repeat", help="매월 반복 거래").add_subparsers(dest="action", required=True)
    repeat.add_parser("add", help="시작일과 거래 정보 입력")
    repeat.add_parser("run", help="지정 월 생성").add_argument("-month", required=True)
    return root


def show_names(store: JournalStore) -> None:
    print(" | ".join(f"{k}({v})" for k, v in store.load_categories().items()))


def prompt(store: JournalStore) -> Transaction:
    day = input("날짜(YYYY-MM-DD) ").strip()
    validate_date(day)
    kind = input("타입(income/expense) ").strip()
    if kind not in ("income", "expense"):
        raise ValueError("income 또는 expense를 입력하세요.")
    show_names(store)
    name = input("카테고리(영어) ").strip()
    if name not in store.load_categories():
        raise ValueError("목록에 있는 이름을 입력하거나 category add로 등록하세요.")
    amount = positive(input("금액(원) "))
    memo = input("메모(선택) ")
    labels = service.tags(input("태그(쉼표 구분, 선택) "))
    return Transaction(day, kind, name, amount, memo, labels)


def table_row(values: tuple[str, ...]) -> str:
    cells = []
    for value, width in zip(values, (42, 10, 7, 16, 10, 16, 0)):
        value = " ".join(value.splitlines()).expandtabs()
        size = sum(2 if east_asian_width(c) in "WF" else 1 for c in value)
        cells.append(value + " " * max(0, width - size))
    return " | ".join(cells).rstrip()


def display(rows: Iterable[Transaction]) -> None:
    count = 0
    for t in rows:
        if not count:
            print(table_row(("ID", "날짜", "유형", "카테고리", "금액(원)", "메모", "태그")))
        print(table_row((t.id, t.date, t.type, t.category, str(t.amount), t.memo, ",".join(t.tags))))
        count += 1
    if not count:
        print("데이터 없음")


@handled
def main() -> None:
    a = parser().parse_args()
    store = JournalStore(getattr(a, "data_dir", "data"))
    if a.cmd == "add":
        t = prompt(store)
        store.save(t)
        print("[저장 완료] id=" + t.id)
    elif a.cmd == "list":
        display(islice(store.entries(), a.limit))
    elif a.cmd == "update":
        keys = ("date", "type", "category", "amount", "memo", "tags")
        service.update(store, a.id, {k: vars(a)[k] for k in keys if vars(a)[k] is not None})
        print("[수정 완료]", a.id)
    elif a.cmd == "delete":
        store.delete(a.id)
        print("[삭제 완료]", a.id)
    elif a.cmd == "search":
        display(service.search(store, a.start, a.end, category=a.category,
                               kind=a.type, q=a.q, tag=a.tag))
    elif a.cmd == "summary":
        service.summary(store, a.month, a.top)
    elif a.cmd == "budget":
        if a.action == "set":
            store.set_budget(a.month, a.amount)
            print("[저장 완료]", a.month, a.amount, "원")
        else:
            print(a.month, store.get_budget(a.month) or "예산 없음")
    elif a.cmd == "category":
        if a.action == "list":
            show_names(store)
        else:
            name = (a.name or input("카테고리명 ")).strip()
            service.category(store, a.action, name)
            print("[완료]", name)
    elif a.cmd == "import":
        print("가져오기 완료", import_csv(store, a.source), "건")
    elif a.cmd == "export":
        print("내보내기 완료", export_csv(store, a.out, a.month, a.start, a.end), "건")
    elif a.cmd == "backup":
        print("백업 완료", extras.backup(store))
    elif a.cmd == "repeat":
        if a.action == "add":
            extras.register(store, prompt(store))
            print("반복 등록 완료")
        else:
            print("반복 생성", extras.generate(store, a.month), "건")
