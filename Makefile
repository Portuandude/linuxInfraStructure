# 자주 쓰는 명령을 짧게 묶어 둔 파일.  `make` 또는 `make help`로 목록 확인.
# 로컬 PC와 개발 서버, 나중에 CI(GitHub Actions)에서도 같은 명령을 쓰는 것이 목표입니다.
# 설명: docs/learning/02-devops/01-dev-environment.md

COMPOSE_DIR := infra
COMPOSE     := docker compose -f docker-compose.yml
COMPOSE_DEV := $(COMPOSE) -f docker-compose.dev.yml
CORE        := nginx app1 app2 app3 db

.DEFAULT_GOAL := help
.PHONY: help env up dev dev-core down ps logs config check test test-int clean loadtest ax-up ax-seed ax-test ax-down

help: ## 사용 가능한 명령 목록
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  make %-10s %s\n", $$1, $$2}'

env: ## infra/.env가 없으면 .env.example에서 만든다
	@test -f $(COMPOSE_DIR)/.env || (cp .env.example $(COMPOSE_DIR)/.env && echo "infra/.env 생성 — 비밀번호를 바꿔 주세요")

up: env ## 운영과 같은 구성으로 전체 스택 기동
	cd $(COMPOSE_DIR) && $(COMPOSE) up -d --build

dev: env ## 개발 모드로 전체 스택 기동 (코드 수정 즉시 반영, DB 포트 127.0.0.1 개방)
	cd $(COMPOSE_DIR) && $(COMPOSE_DEV) up -d --build

dev-core: env ## 개발 모드, 모니터링 없이 Nginx·App·DB만 (가벼운 PC용)
	cd $(COMPOSE_DIR) && $(COMPOSE_DEV) up -d --build $(CORE)

down: ## 컨테이너 중지·삭제 (DB 데이터 볼륨은 유지)
	cd $(COMPOSE_DIR) && $(COMPOSE_DEV) down

ps: ## 컨테이너 상태 확인
	cd $(COMPOSE_DIR) && $(COMPOSE) ps

logs: ## App 로그 따라보기 (Ctrl+C로 종료)
	cd $(COMPOSE_DIR) && $(COMPOSE) logs -f app1 app2 app3

config: env ## 개발 모드에서 실제로 적용될 최종 설정 출력 (오버레이 결과 확인용)
	cd $(COMPOSE_DIR) && $(COMPOSE_DEV) config

check: ## 기동 후 간단 점검: LB 분산, readiness
	@for i in 1 2 3 4 5 6; do curl -s localhost/ | grep -o '"instance":"[^"]*"'; done
	@curl -s -o /dev/null -w "ready: %{http_code}\n" localhost/ready

test: ## App 단위 테스트 (DB 불필요, Node 설치 필요)
	cd infra/app && npm ci && npm test

test-int: ## App 통합 테스트 — make dev 로 DB가 127.0.0.1:5432에 떠 있어야 함
	cd infra/app && PGHOST=127.0.0.1 npm run test:integration

clean: ## ⚠️ 컨테이너 + DB/모니터링 데이터 볼륨까지 삭제 (처음 상태로)
	cd $(COMPOSE_DIR) && $(COMPOSE_DEV) down -v

loadtest: ## k6 기본 부하 테스트 (baseline.js)
	cd $(COMPOSE_DIR) && $(COMPOSE) --profile loadtest run --rm k6 run /scripts/baseline.js

# ---- AX 백오피스 (ax/) — 설명: docs/learning/04-ax/ ----
ax-up: ## AX 백오피스(Django + PostgreSQL) 기동 → http://localhost:8000
	cd ax && docker compose up -d --build

ax-seed: ## AX 데모 계정(admin / admin1234!)과 샘플 요청 12건 생성
	cd ax && docker compose exec web python manage.py seed_demo

ax-test: ## AX 테스트 (Python 3.13 + pip install -r ax/requirements.txt 필요, DB는 SQLite 자동)
	cd ax && python manage.py test

ax-down: ## AX 백오피스 중지
	cd ax && docker compose down
