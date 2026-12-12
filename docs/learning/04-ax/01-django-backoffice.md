# AX 01. Django로 사내 백오피스 만들기 — 모델, 화면, 관리자

> 결과물: [ax/](../../../ax/README.md) · 관련 파일: `ax/automation/models.py`, `views.py`, `admin.py`, `templates/`

## 1. 이번에 배울 것

- Django가 요청 하나를 처리하는 흐름(URL → View → Model → Template)을 내 말로 설명한다.
- 모델을 바꾸면 **마이그레이션**으로 DB 구조를 바꾸는 이유를 이해한다.
- 화면은 서버에서 그리고(Django 템플릿), 일부만 jQuery로 비동기 처리하는 **Django 풀스택** 방식을 익힌다.

## 2. 개념 설명

### Django의 MTV 구조

```
브라우저 ──GET /requests/──▶ urls.py ──▶ views.request_list()
                                            │ ① DB 조회 (Model / ORM)
                                            │    WorkRequest.objects.filter(...)
                                            │ ② HTML 그리기 (Template)
                                            ▼    request_list.html
브라우저 ◀────────── HTML ──────────────────┘
```

| 이름 | 하는 일 | 이 프로젝트에서 |
|---|---|---|
| **M**odel | 데이터 구조 + DB 접근 | `WorkRequest`, `AutomationRun` |
| **T**emplate | HTML 모양 | `templates/automation/*.html` |
| **V**iew | 요청을 받아 모델과 템플릿을 연결 | `views.py` 의 함수들 |

> 다른 프레임워크의 MVC와 같은 생각입니다. Django는 "Controller" 역할을 프레임워크(URL 라우팅)가 하고,
> 우리가 쓰는 View가 MVC의 Controller에 해당합니다.

### ORM — SQL 대신 파이썬으로 DB 다루기

```python
# SELECT * FROM work_request WHERE priority='urgent' ORDER BY created_at DESC
WorkRequest.objects.filter(priority="urgent")

# 분류별 개수 (GROUP BY)
WorkRequest.objects.values("category").annotate(n=Count("id"))
```

ORM을 쓰면 SQL 인젝션을 기본적으로 막아 주고, SQLite ↔ PostgreSQL을 코드 수정 없이 바꿀 수 있습니다.
대신 **N+1 문제**(목록 20개를 그리면서 작성자를 20번 따로 조회)를 조심해야 해서 `select_related("requester")`를 씁니다.

### 마이그레이션

모델(파이썬 클래스)을 바꾸면 DB 테이블도 바뀌어야 합니다. 그 "변경 내역서"가 마이그레이션 파일입니다.

```bash
python manage.py makemigrations   # 모델 변경 → migrations/000X_*.py 생성 (Git에 커밋)
python manage.py migrate          # 실제 DB에 적용
```

CI에서는 `makemigrations --check`로 "모델은 바꿨는데 마이그레이션 파일을 안 만든 실수"를 잡습니다.

### Django Admin = 공짜 백오피스

`admin.py`에 몇 줄만 적으면 목록·검색·필터·수정 화면이 생깁니다. 운영팀이 쓰는 내부 도구를 빠르게 만들 때
가장 먼저 꺼내는 무기입니다. 이 프로젝트는 **"선택한 요청을 AI로 다시 분류"** 일괄 작업(action)을 추가했습니다.

### Django 템플릿 + jQuery

페이지 전체는 서버가 그리고, "다시 분류" 버튼처럼 **화면 일부만 바뀌는 곳**만 jQuery AJAX로 처리합니다.
POST 요청에는 CSRF 토큰이 필요하므로 `app.js`에서 쿠키의 `csrftoken`을 헤더에 자동으로 붙입니다.

```javascript
$.ajaxSetup({ headers: { 'X-CSRFToken': getCookie('csrftoken') } });
$.post(url).done(function (d) { $('[data-field=category]').text(d.category); });
```

## 3. 실습

```bash
cd ax
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo          # admin / admin1234!
python manage.py runserver
```

1. http://127.0.0.1:8000 에 로그인 → 대시보드 확인
2. "요청하기"에서 `지난주 신규 렌탈 고객 목록 엑셀로 주세요` 등록 → 분류 결과 확인
3. http://127.0.0.1:8000/admin/ → 업무 요청 → 필터·검색 사용, 여러 건 선택 후 "AI로 다시 분류"
4. **직접 바꿔 보기**: `models.py`의 `Category`에 `LEGAL = "legal", "법무"`를 추가하고
   `python manage.py makemigrations` → 생성된 파일을 열어 보기. `python manage.py test`가 깨지는지 확인
   (힌트: `prompts.py`의 스키마는 자동으로 따라오지만, 규칙 기반 키워드는 직접 추가해야 함)
5. `python manage.py shell` 에서 ORM 연습:
   ```python
   from automation.models import WorkRequest
   WorkRequest.objects.filter(automatable=True).count()
   WorkRequest.objects.values("assigned_team").annotate(n=Count("id"))   # from django.db.models import Count
   ```

## 4. 이 저장소에서 실제로 만든 것

| 파일 | 내용 |
|---|---|
| `models.py` | 요청·실행 기록 모델, 선택지(TextChoices), 인덱스 |
| `views.py` | 대시보드, 목록(필터·검색·페이지), 등록, 상세(담당자 수정), AJAX 재분류, 리포트 |
| `admin.py` | 목록 컬럼·필터·검색·인라인·일괄 작업 |
| `templates/`, `static/` | 화면, jQuery 스크립트, CSS |
| `tests/test_views.py` | 로그인 필요 여부, 등록 → 분류, 사람 수정 추적, AJAX 응답, 모든 화면 렌더링 |

## 5. 확인 문제 / 면접 대비

1. Django에서 요청 하나가 처리되는 순서를 그림 없이 설명해 보세요.
2. 마이그레이션 파일을 Git에 커밋해야 하는 이유는?
3. N+1 문제란? 이 프로젝트에서 어디서 어떻게 막았나요?
4. AJAX POST에 CSRF 토큰이 필요한 이유는? 없으면 어떤 공격이 가능한가요?
5. Django Admin만으로 충분한 경우와, 별도 화면을 만들어야 하는 경우를 하나씩 들어 보세요.
6. (꼬리 질문) 목록이 10만 건이 되면 무엇이 느려질까요? → 인덱스, 페이지네이션, `count()` 비용

## 6. 다음 단계

→ [02. LLM 자동화 봇](02-llm-automation-bot.md): 요청을 AI가 분류하는 부분을 뜯어봅니다.
