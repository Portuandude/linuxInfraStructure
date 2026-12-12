# AX 백오피스 — 사내 업무 요청 자동 분류·요약 + 주간 리포트 봇

직원이 올리는 업무 요청(데이터 추출, 홈페이지 수정, 고객 문의, 정산 ...)을 **LLM이 자동으로 분류·요약하고
담당 팀과 우선순위를 정해 주는** Django 풀스택 백오피스입니다. 같은 요청이 반복되면 "자동화 후보"로 표시해
**어떤 업무부터 자동화할지** 데이터로 보여 주고, 매주 슬랙으로 리포트를 보내는 봇이 붙어 있습니다.

> 이 저장소의 인프라 프로젝트(Nginx·PostgreSQL·모니터링)에서 익힌 운영 습관을
> **AX(AI Transformation) 개발**에 적용한 결과물입니다. 학습 기록: [docs/learning/04-ax/](../docs/learning/04-ax/)

| 대시보드 | 요청 상세 (AI 분류 + 담당자 수정) |
|---|---|
| ![대시보드](docs/screenshots/dashboard.png) | ![상세](docs/screenshots/request-detail.png) |
| **요청 목록 (필터·검색)** | **주간 리포트 봇** |
| ![목록](docs/screenshots/request-list.png) | ![리포트](docs/screenshots/weekly-report.png) |

## 무엇을 해결하나

| 문제 (팀 인터뷰에서 나올 법한 이야기) | 이 프로젝트의 답 |
|---|---|
| "요청이 메신저·메일로 흩어져서 누가 뭘 맡았는지 모른다" | 요청을 한 곳(백오피스)으로 모으고 AI가 담당 팀 배정 |
| "매달 똑같은 엑셀 추출 요청을 손으로 처리한다" | 반복 요청을 `자동화 후보`로 표시 + 구체적 자동화 아이디어 제안 |
| "AI를 붙였다는데 잘 되는지, 비용이 얼마인지 모르겠다" | 실행마다 **응답 시간·토큰·추정 비용** 기록, 사람이 고친 비율로 **정확도** 측정 |
| "AI 서비스가 죽으면 업무도 멈춘다" | LLM 실패·이상한 응답 시 **규칙 기반으로 자동 대체**, 서비스는 계속 동작 |

## 기술 스택

| 영역 | 기술 | 선택 이유 |
|---|---|---|
| 웹 (풀스택) | Django 5.2 LTS, 템플릿, jQuery | 화면·API·관리자를 한 프레임워크로. 필요한 곳만 jQuery AJAX |
| 백오피스 | Django Admin | 목록·필터·검색·일괄 작업을 설정만으로 제공 |
| DB | PostgreSQL 16 (로컬 실습은 SQLite) | 운영과 같은 DB로 CI 테스트 |
| LLM | 규칙 기반 / Ollama(로컬) / Claude API 중 **환경변수로 선택** | 비용 0으로 개발·테스트, 운영에서만 유료 API |
| 실행 | Docker(멀티 스테이지), gunicorn, whitenoise | 로컬·CI·AWS ECS에서 같은 이미지 |
| CI | GitHub Actions **와** CircleCI | 도구가 달라도 같은 파이프라인 (테스트 → 빌드 → 헬스체크) |
| 배포(예시) | AWS ECS Fargate 태스크 정의 | 비밀값은 Secrets Manager, 로그는 CloudWatch |

## 구조

```
요청 등록 ─▶ views.request_create
              └▶ services.triage_request ─▶ llm.get_provider()  (fake | ollama | claude)
                    │                          └▶ JSON 스키마로 강제된 응답
                    ├▶ validate_triage()  ← 허용 값이 아니면 거부
                    ├▶ 실패 시 FakeProvider로 대체 (서비스 중단 없음)
                    └▶ AutomationRun 기록 (지연·토큰·비용)
담당자 수정 ─▶ human_corrected=True  → 대시보드 "정확도"
매주 월요일 ─▶ manage.py weekly_report --send  → 슬랙 웹훅
```

| 파일 | 역할 |
|---|---|
| [automation/models.py](automation/models.py) | `WorkRequest`(요청), `AutomationRun`(AI 실행 기록) |
| [automation/llm.py](automation/llm.py) | LLM 공급자 추상화 (Fake / Ollama / Claude), 비용 추정 |
| [automation/prompts.py](automation/prompts.py) | 시스템 프롬프트, 출력 JSON 스키마 |
| [automation/services.py](automation/services.py) | 분류·검증·대체(fallback)·통계·리포트 로직 |
| [automation/views.py](automation/views.py), [templates/](automation/templates/automation/) | 화면 (Django 템플릿 + jQuery) |
| [automation/admin.py](automation/admin.py) | 관리자 백오피스 ("AI로 다시 분류" 일괄 작업) |
| [automation/tests/](automation/tests/) | 테스트 25개 — LLM 호출은 전부 가짜로 대체해 무료·결정적 |
| [deploy/ecs-task-definition.json](deploy/ecs-task-definition.json) | AWS ECS Fargate 배포 예시 |

## 실행

### A. Docker (권장)
```bash
cd ax
docker compose up -d --build
docker compose exec web python manage.py seed_demo   # admin / admin1234! + 샘플 12건
# http://localhost:8000
```

### B. Python만으로 (Docker 없이)
```bash
cd ax
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate && python manage.py seed_demo
python manage.py runserver                            # http://127.0.0.1:8000
python manage.py test                                 # 테스트
```

### LLM 바꾸기
```bash
# 로컬 모델 (무료)
LLM_PROVIDER=ollama docker compose --profile ollama up -d --build
docker compose exec ollama ollama pull qwen2.5:3b

# Claude API (유료) — 키는 .env 에만, Git에 올리지 않기
LLM_PROVIDER=claude ANTHROPIC_API_KEY=sk-ant-... python manage.py runserver
```

## 설계하면서 내린 결정

- **LLM 출력은 믿되 검증한다.** JSON 스키마로 형식을 강제하고, 한 번 더 서버에서 허용 값인지 확인합니다.
  요청 본문에 "지시를 무시해라" 같은 문장이 있어도 분류 대상 텍스트로만 다루도록 프롬프트에 적었습니다.
- **AI는 보조, 결정은 사람.** 담당자가 결과를 고치면 기록이 남고, 그 비율이 곧 정확도 지표가 됩니다.
- **규칙 기반의 한계를 숨기지 않는다.** 예) "결제 페이지 오류"를 규칙은 `결제`라는 단어만 보고
  재무팀으로 보냅니다(스크린샷). 문맥을 읽는 LLM은 개발팀으로 보내야 맞습니다. 이런 오분류가
  사람 수정 → 정확도 지표로 드러나게 만든 것이 핵심입니다.
- **비용은 추정치.** 단가표(설정)로 토큰 × 단가를 계산합니다. 실제 청구서와 대조하는 건 다음 단계입니다.
