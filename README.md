# 나만의 용돈 기입장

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
