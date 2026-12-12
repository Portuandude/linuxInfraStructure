# Linux Infrastructure Portfolio — 300인 규모 가상 사내 서비스

단순 웹앱 개발이 아니라, **Linux 서버 구축 → 네트워크 구성 → Docker 기반 서비스 운영 →
로드밸런싱 → 데이터베이스 → 모니터링 → 부하 테스트 → 장애 발생/대응**까지 전 과정을 다루는
시스템/필드 엔지니어 포트폴리오 프로젝트입니다.

> 🤖 **AX 백오피스**: Django + LLM으로 사내 업무 요청을 자동 분류·요약하는 서비스는 [ax/](ax/README.md)에 있습니다.
>
> 📚 **학습 로드맵**: 이 프로젝트를 AX·DevOps·CI/CD·인프라·MLOps 5개 트랙으로 확장하며 공부한 기록은
> [docs/learning/](docs/learning/README.md)에 있습니다.

## 목표

- 300명 규모 사내 서비스를 가정한 인프라를 처음부터 설계하고 구축
- Docker Compose로 다중 서비스(App / DB / LB / Monitoring)를 오케스트레이션
- 부하 테스트로 실제 트래픽 상황을 재현하고 병목을 분석
- 의도적으로 장애를 주입하고, 감지 → 대응 → 복구 → 회고까지 기록

## 아키텍처 개요

```
                ┌────────────┐
   Client ───▶ │ Nginx (LB) │
                └─────┬──────┘
                      │
          ┌───────────┼───────────┐
          ▼           ▼           ▼
      App #1       App #2       App #3
          │           │           │
          └─────┬─────┴─────┬─────┘
                ▼           ▼
             PostgreSQL   Redis(캐시, 선택)

      Prometheus ── scrape ──▶ App / Nginx / node-exporter / cAdvisor
      Grafana    ── visualize ──▶ Prometheus
```

자세한 설계는 [docs/architecture.md](docs/architecture.md), [docs/network-design.md](docs/network-design.md) 참고.

## 기술 스택

| 영역 | 기술 |
|---|---|
| OS | Ubuntu 26.04 LTS |
| 컨테이너 | Docker, Docker Compose |
| 로드밸런서 | Nginx |
| 애플리케이션 | Node.js |
| 데이터베이스 | PostgreSQL |
| 모니터링 | Prometheus, Grafana, node-exporter, cAdvisor |
| 부하 테스트 | k6 |
| 장애 시뮬레이션 | docker stop/pause, tc(네트워크 지연), cgroup 리소스 제한 |

## 디렉터리 구조

```
linuxinfrastructure/
├── docs/                    # 설계 문서, 장애 리포트, 부하 테스트 결과
├── infra/                   # 인프라 구성 (docker-compose, 서비스별 설정)
│   ├── nginx/               # 로드밸런서 설정
│   ├── app/                 # 애플리케이션 코드
│   ├── db/                  # DB 초기화 스크립트
│   └── monitoring/          # Prometheus / Grafana 설정
├── scripts/                 # 운영/테스트 자동화 스크립트
│   ├── loadtest/            # k6 부하 테스트 스크립트
│   └── failover-test/       # 장애 주입 스크립트
├── .env.example
└── .gitignore
```

## 진행 현황

- [x] 개발 환경 점검 (OS/CPU/RAM/Docker/네트워크/포트)
- [x] 프로젝트 디렉터리 스캐폴딩
- [x] 네트워크/컨테이너 설계 확정
- [x] 로드밸런서 구성 ([infra/nginx](infra/nginx/README.md))
- [x] 애플리케이션 구현 ([infra/app](infra/app/README.md) — Node.js/Express, `/health`·`/metrics` 포함)
- [x] 데이터베이스 구성 (PostgreSQL, 게시판+예약 스키마 — [infra/db](infra/db/README.md))
- [x] 모니터링 스택 구성 (Prometheus+Grafana — [infra/monitoring](infra/monitoring/README.md))
- [x] 부하 테스트 수행 (k6, baseline 20VU/peak 300VU — [scripts/loadtest](scripts/loadtest/README.md), 결과는 [docs/loadtest-results](docs/loadtest-results/))
- [x] 장애 시나리오 설계 및 대응 기록 (App 인스턴스 장애/DB 연결 끊김/네트워크 지연/CPU 고갈 4종 —
      [scripts/failover-test](scripts/failover-test/README.md), 결과는 [docs/incident-reports](docs/incident-reports/))

## 이번 프로젝트에서 실제로 찾은 문제와 고친 것

부하/장애 테스트를 실행하며 발견하고 고친 실제 이슈들 (자세한 내용은 각 링크의 장애 리포트 참고):

1. **[Nginx 기본 설정 충돌](docs/incident-reports/2026-09-13-ratelimit-503.md)** — 베이스 이미지의 `default.conf`가 우리 설정보다 먼저 매칭되어 모든 API가 404
2. **[Rate limit이 300 VU의 82%를 차단](docs/incident-reports/2026-09-13-ratelimit-503.md)** — 외부 공개 서비스 기준 IP당 제한을 사내 서비스에 그대로 적용한 설계 실수
3. **[`.env` 파일 위치 오류](docs/incident-reports/2026-09-13-ratelimit-503.md)** — `docker compose`가 실행 디렉터리(`infra/`) 기준으로 `.env`를 찾는데 문서는 루트에 복사하도록 안내
4. **[장애 주입 스크립트의 네트워크 인터페이스 오판](docs/incident-reports/2026-09-13-network-latency-test.md)** — 다중 네트워크 컨테이너에서 `eth0`가 의도한 네트워크가 아니었음 (Docker의 인터페이스 할당 순서는 compose.yml의 목록 순서와 무관)
5. **[느린-정상 인스턴스가 자동 배제되지 않는 한계 발견](docs/incident-reports/2026-09-13-cpu-exhaustion-test.md)** — passive health check는 에러만 감지, 응답 지연은 감지 못함 (향후 개선 과제로 기록)

## 시작하기

`make help`로 명령 목록을 볼 수 있습니다. (자세한 설명: [DevOps 01](docs/learning/02-devops/01-dev-environment.md))

```bash
make up      # 운영과 같은 구성으로 기동 (infra/.env 없으면 자동 생성)
make dev     # 개발 모드: 코드 수정 즉시 반영, DB 포트 127.0.0.1 개방
make down
```

직접 실행하려면:

```bash
# .env는 docker compose 실행 위치(infra/) 기준으로 로드되므로 infra/.env로 복사
cp .env.example infra/.env
# infra/.env 값 채운 뒤
cd infra
docker compose up -d
```

기동 후:
- App: http://localhost/
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3001 (admin / `.env`의 `GRAFANA_ADMIN_PASSWORD`)
