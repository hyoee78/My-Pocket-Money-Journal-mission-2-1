"""거래 구조와 기본 카테고리."""
from dataclasses import dataclass, field
from datetime import date
from uuid import uuid4

DEFAULT_CATEGORIES = {
    "salary": "급여",
    "food": "식비",
    "transport": "교통비",
    "shopping": "쇼핑",
    "kids_education": "아이들 교육비",
    "living": "주거·고정비",
    "health": "의료비",
    "leisure": "여가",
    "savings": "저축",
    "etc": "기타",
}


def validate_date(value: str) -> None:
    try:
        if date.fromisoformat(value).isoformat() != value:
            raise ValueError
    except (ValueError, TypeError):
        raise ValueError("실제 날짜를 YYYY-MM-DD 형식으로 입력하세요.") from None


def validate_amount(value: int) -> None:
    if type(value) is not int or value <= 0:
        raise ValueError("금액은 1원 이상의 정수로 입력하세요.")


@dataclass(frozen=True)
class Transaction:
    date: str
    type: str
    category: str
    amount: int
    memo: str = ""
    tags: tuple[str, ...] = ()
    id: str = field(default_factory=lambda: "TX-" + uuid4().hex)

    def __post_init__(self) -> None:
        validate_date(self.date)
        validate_amount(self.amount)
        if self.type not in ("income", "expense"):
            raise ValueError("수입은 income, 지출은 expense로 입력하세요.")
        if not self.category.strip():
            raise ValueError("카테고리 이름을 입력하세요.")
