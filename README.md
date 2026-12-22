# 나만의 용돈 기입장

### [💜 라일락 가계부 열기 ↗](https://lilac-pocket-journal.luckyaudio.chatgpt.site)

개인용 웹 가계부는 소유자 계정으로 로그인해 이용하세요. 거래는 브라우저에 저장되며 아래 Python 프로그램과 동기화되지 않습니다.

## Python 콘솔 프로그램

Python 3.10 이상과 표준 라이브러리만 사용합니다. Windows PowerShell에서 압축을 풀고 budget_app과 tests가 보이는 폴더에서 한 줄씩 실행합니다. 정상 종료 코드는 0, 입력·파일 오류는 1입니다. 모든 명령과 하위 명령 뒤에 -help를 붙일 수 있습니다.

## 처음 사용하기

아래 예시는 비어 있는 연습 폴더에서 시작합니다. 실제 사용 시 -data-dir demo를 빼면 현재 폴더의 data에 저장됩니다. 한 번에 프로그램 하나만 실행하세요.

~~~powershell
python -m budget_app -help
python -m budget_app -data-dir demo category list
python -m budget_app -data-dir demo add
~~~

날짜, 유형, 영어 카테고리, 원 단위 양의 정수, 메모, 태그를 차례로 입력합니다. 예시 입력은 다음과 같습니다.

~~~text
2026-12-15
expense
kids_education
30000
영어 교재
학교,책
~~~

메모와 태그는 Enter로 생략할 수 있습니다. 수입은 income, 지출은 expense입니다. 저장 후 표시된 TX-로 시작하는 전체 ID를 복사하세요.

## 조회와 예산

~~~powershell
python -m budget_app -data-dir demo list -limit 3
python -m budget_app -data-dir demo search -from 2026-12-01 -to 2026-12-31 -category kids_education -type expense -q 교재 -tag 책
python -m budget_app -data-dir demo budget set -month 2026-12 -amount 25000
python -m budget_app -data-dir demo budget get -month 2026-12
python -m budget_app -data-dir demo summary -month 2026-12 -top 3
~~~

목록 기본값은 10건입니다. 날짜 양끝을 포함하며 모든 검색 조건을 동시에 만족해야 합니다. 메모는 대소문자를 무시한 부분 검색, 태그는 정확히 일치하는 항목을 찾습니다. 예시 한 건만 있다면 잔액은 -30000원, 사용률은 120.0%이며 초과 경고가 나옵니다. 저축도 expense로 입력하면 지출에 포함됩니다.

## 카테고리와 CSV

~~~powershell
python -m budget_app -data-dir demo category add -name books
python -m budget_app -data-dir demo category remove -name books
python -m budget_app -data-dir demo export -out december.csv -month 2026-12
python -m budget_app -data-dir demo export -out week.csv -from 2026-12-14 -to 2026-12-20
python -m budget_app -data-dir copy import -from december.csv
~~~

-name을 생략하면 직접 입력합니다. 거래 또는 반복 규칙에서 사용 중인 카테고리와 마지막 카테고리는 삭제를 차단합니다. 내보내기는 월 또는 시작일과 종료일 한 쌍을 지정합니다. 기존 파일은 덮어쓰지 않으므로 다시 실행할 때 새 이름을 쓰세요.

UTF-8, 첫 줄 헤더가 필요합니다. 가져오기 전에 해당 카테고리를 등록하세요.

| 열 | 필수 | 값 |
|---|---|---|
| date | 예 | YYYY-MM-DD |
| type | 예 | income 또는 expense |
| category | 예 | 등록된 영어 이름 |
| amount | 예 | 양의 정수, 원 |
| memo | 선택 | 문자열 |
| tags | 선택 | 쉼표 구분 문자열 |

~~~csv
date,type,category,amount,memo,tags
2026-12-15,expense,kids_education,30000,영어 교재,"학교,책"
~~~

선택 열은 헤더에서 제외할 수 있습니다. 잘못된 행이 있으면 전체 가져오기를 취소합니다. 새 CSV의 행은 메모리에서 날짜순으로 정렬한 후 기존 거래와 한 줄씩 병합합니다. 매번 새 ID를 발급하므로 같은 파일을 다시 가져오면 중복됩니다. 위 예시는 별도 copy 폴더로 가져옵니다.

## 반복 거래와 백업

~~~powershell
python -m budget_app -data-dir demo repeat add
~~~

add와 같은 순서로 시작일 2026-01-31, expense, living, 50000, 관리비, 고정을 입력합니다.

~~~powershell
python -m budget_app -data-dir demo repeat run -month 2026-02
python -m budget_app -data-dir demo repeat run -month 2026-02
python -m budget_app -data-dir demo backup
~~~

지정 월에 시작일이 지난 규칙을 일괄 생성합니다. 해당 일이 없으면 말일을 사용합니다. 위 예시는 2월 28일에 한 건, 두 번째 실행에서 0건입니다. 생성된 거래를 삭제하면 다시 생성할 수 있습니다. 백업은 저장 폴더에 날짜와 시각이 붙은 ZIP으로 생성됩니다. 복원 시 새 폴더에 풀고 -data-dir로 지정하세요.

## 수정과 삭제

TX-ID를 첫 거래의 실제 ID로 바꿔 실행합니다. 수정은 옵션 방식으로 고정하며 지정한 필드만 바뀝니다. -date, -type, -category, -amount, -memo, -tags를 지원합니다. 삭제 전 ID를 확인하세요.

~~~powershell
python -m budget_app -data-dir demo update -id TX-ID -amount 32000 -memo 수학교재 -tags 학교,수학
python -m budget_app -data-dir demo delete -id TX-ID
python -m unittest discover -s tests -v
~~~

## 저장 구조와 설계

JSONL(제이슨 라인스)은 한 줄에 JSON 객체 한 개를 담는 UTF-8 형식입니다. 최초 실행 시 세 파일을 생성합니다.

| 기본 위치 | 한 줄의 필드 |
|---|---|
| data/transactions.jsonl | id, date, type, category, amount, memo, tags 배열 |
| data/categories.jsonl | name, label |
| data/budgets.jsonl | month, amount |
| data/recurring.jsonl | 첫 반복 등록 시 생성, 거래와 같은 구조 |

빈 카테고리 파일에는 salary(급여), food(식비), transport(교통비), shopping(쇼핑), kids_education(아이들 교육비), living(주거·고정비), health(의료비), leisure(여가), savings(저축), etc(기타)를 자동 등록합니다.

- models.py의 Transaction은 거래 구조와 검사를 담당합니다. amount는 int, tags는 tuple[str, ...]로 입력 형태를 표시합니다.
- storage.py는 거래 날짜 내림차순을 유지합니다. entries는 yield로 요청받은 거래만 전달하며 목록은 필요한 건수에서 멈춥니다. 추가·수정·삭제 시 파일을 순차 재작성하고 임시 파일 기록에 성공하면 os.replace로 교체합니다. 대량 등록은 CSV를 권장합니다.
- service.py는 수정, 검색, 카테고리 정책과 월별 합계를 처리합니다. 지출 합계만 카테고리별로 기억합니다.
- cli.py의 handled 데코레이터는 오류 안내와 종료 코드를 한 곳에서 처리합니다. 표는 한글 너비를 고려하며 긴 값은 자르지 않습니다.
- exchange.py는 CSV 변환, extras.py는 반복 생성과 백업을 담당합니다. __main__.py가 프로그램을 시작합니다.

공개 저장소에는 실제 거래 파일과 백업을 올리지 마세요. 백업은 암호화되지 않습니다.

## 클래스별 책임과 분리 이유

| 클래스 | 담당하는 일 | 다른 계층에 맡기는 일과 이유 |
|---|---|---|
| `models.Transaction` | 한 거래의 필드와 유일 ID를 정의하고 생성 시 날짜·유형·양의 정수 금액·빈 카테고리를 검사한다. | 파일을 열지 않는다. 직접 입력과 CSV 가져오기가 같은 거래 규칙을 공유하며 파일 없이도 단위 테스트할 수 있다. |
| `storage.JournalStore` | 파일 초기화, 거래 순회, 등록 카테고리 확인, 날짜순 재작성과 원자적 교체를 맡는다. | 검색 조건과 지출 순위는 서비스에 맡긴다. 저장 방식이 바뀌어도 합계 계산을 다시 작성할 필요가 없다. |
| `cli.Parser` | 명령과 옵션을 해석하고 잘못된 인자를 공통 오류 처리로 넘긴다. | 파일 갱신에는 관여하지 않는다. 옵션 이름이 바뀌어도 거래 구조와 저장 규칙을 유지할 수 있다. |

서비스 계층은 `service.py`의 함수로 구성한다. 예를 들어 수정 시 CLI가 지정한 필드만 모으고, `service.update`가 ID로 원본을 찾아 `replace`로 새 거래를 만든다. 이때 모델 검증을 다시 거친 뒤 `JournalStore.save`가 파일을 교체한다. 따라서 금액 오류가 있으면 원본을 쓰기 전에 중단한다.

## 데코레이터로 오류 처리와 진단 로그 분리

`cli.py`에서 `@handled`를 `main`에 한 번 적용한다. 모든 명령에서 같은 예외 처리 코드를 반복하지 않도록 실행 전후의 공통 처리를 분리했다.

- **예외 처리** — 정상 실행은 0을 반환한다. 잘못된 값, 파일 접근 오류, CSV 오류 등은 원인과 해결 힌트를 출력하고 1을 반환한다. 입력 중단도 같은 경로로 처리한다.
- **진단 로그** — 오류 메시지는 표준 오류 출력(`sys.stderr`)으로 보내 정상 결과(`stdout`)와 분리한다. 조회 결과를 파일로 돌려도 오류 문구가 섞이지 않는다. 별도 실행 이력 파일이나 시간 측정은 구현하지 않았다.
- **입력 검증** — `positive`는 양수 옵션을, `Transaction.__post_init__`은 거래 자체의 규칙을, `JournalStore.save`는 등록 여부를 확인한다. 검증 실패를 예외로 전달하고 데코레이터가 사용자 안내를 맡는다. 이렇게 나누면 CSV 가져오기에서도 같은 모델 검사를 재사용할 수 있다.

## 타입 힌트가 개발에 주는 이점

| 실제 코드의 입출력 계약 | 실수를 줄이는 방법 |
|---|---|
| `set_budget(self, month: str, amount: int) -> None` | 정적 검사 도구는 실행 전에 `store.set_budget("2026-12", "25000")`에서 문자열 금액을 발견할 수 있다. 올바른 호출은 `store.set_budget("2026-12", 25000)`이다. |
| `entries(self) -> Iterator[Transaction]` | `for t in store.entries():`에서 편집기가 t를 거래 객체로 추론한다. `t.`를 입력하면 amount, category 등을 자동완성하고 `t.amout` 같은 오타를 찾는 데 도움을 준다. |
| `get_budget(self, month: str) -> int \| None` | 예산 미설정 시 None이 가능함을 알 수 있다. summary는 예산이 있을 때만 나눗셈을 수행한다. |

타입 힌트는 실행 중 값을 자동 변환하거나 차단하지 않는다. 예를 들어 -1은 int이므로 정적 검사만으로는 부족하다. 실행 시 `validate_amount`가 0 이하를 거부한다.

## JSONL과 CSV 비교 및 선택 근거

| 비교 기준 | JSONL (내부 저장) | CSV (가져오기·내보내기) |
|---|---|---|
| 자료형 | 숫자와 문자열, 배열을 구별한다. | 기본적으로 문자열로 읽어 금액을 정수로 변환해야 한다. |
| 태그와 메모 | 태그 배열을 그대로 표현하고 메모 줄바꿈을 이스케이프한다. | 여러 태그는 한 칸에 합친다. 쉼표와 따옴표 처리는 csv 모듈에 맡긴다. |
| 용량과 호환성 | 행마다 필드명을 반복해 용량이 커질 수 있다. | 헤더를 한 번만 쓰며 엑셀에서 표로 열기 편하다. |
| 순차 읽기 | 한 줄이 한 객체여서 오류 행을 찾기 쉽다. | 순차 읽기가 가능하다. 따옴표 안의 줄바꿈 때문에 한 레코드가 여러 줄에 걸칠 수 있다. |

예를 들어 아이들 교육비 거래의 태그는 JSONL에 `["영어","학원"]`으로 저장하고 CSV에는 `"영어,학원"` 한 칸으로 내보낸다. 내부에서는 ID와 태그 구조 유지가 중요해 JSONL을 선택했다. 외부 교환에서는 표 호환성을 우선해 CSV를 사용한다.

## 10만 건에서의 병목과 확장 전략

**확인한 결과** — 임시 폴더에 2026-12-01 식비 1원 거래를 서로 다른 ID로 100,000건 생성했다. 거래 파일의 `read_rows`가 반환한 행 수를 세었다. 목록과 동일한 `islice(store.entries(), 10)`은 10행만 요청했다. `summary(store, "2026-12", 3)`는 100,000행을 읽고 총 지출 100,000원을 계산했다. 측정값은 파이썬에서 처리한 거래 행 수이며 디스크 읽기 횟수나 실행 시간은 아니다.

거래 수를 N, 새 CSV 행 수를 M, 지출 분류 수를 K라고 하자. 아래 개선안은 향후 적용할 수 있는 설계다.

| 작업 | 현재 비용과 병목 | 개선안 |
|---|---|---|
| 최신 목록 | 날짜 내림차순이므로 요청 건수까지만 읽는다. 한 번에 한 건씩 전달해 거래 수에 비례하는 메모리가 필요하지 않다. | 정렬 순서를 유지하고 목록 전체를 리스트로 변환하지 않는다. |
| 검색·월별 요약 | 검색은 시작일보다 오래된 거래에서 멈출 수 있다. 메모 검색과 현재 월별 요약은 최악 O(N)이며 각 행을 JSON으로 해석한다. 요약의 분류별 합계 공간은 O(K)다. | 월의 첫날과 말일을 검색 범위로 넘겨 이전 달에서 멈춘다. 더 커지면 월별 JSONL로 나눠 해당 월만 읽는다. |
| 추가·수정·삭제 | 원자적 교체를 위해 O(N) 재작성과 원본 크기에 가까운 임시 공간이 필요하다. 수정은 ID 탐색도 먼저 수행한다. | 여러 건을 모아 한 번에 병합한다. 월별 분할 시 날짜가 바뀌는 수정에는 두 파일의 일관성을 위한 복구 기록이 필요하다. |
| CSV 가져오기 | 기존 거래는 순차 병합하지만 새 M건은 메모리에 모은다. 정렬 O(M log M), 병합 O(N+M), 추가 메모리 O(M)이다. | 예를 들어 5,000건씩 정렬한 임시 파일을 만들고 heapq.merge로 순차 병합한다. 모든 검증에 성공한 뒤에만 원본을 교체한다. |
