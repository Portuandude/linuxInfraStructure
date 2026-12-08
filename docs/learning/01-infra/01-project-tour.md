# [인프라 01] 현재 프로젝트 둘러보기 — 컨테이너, 네트워크, 로드밸런서, 모니터링

## 이번에 배울 것

- 이 저장소가 어떤 부품(컨테이너)으로 이루어져 있고, 요청 하나가 어떤 길로 흘러가는지
- 네트워크를 3개로 나눈 이유, 로드밸런서가 장애를 피해 가는 원리
- 모니터링(Prometheus·Grafana)이 무엇을 모으고 어떻게 보여주는지

---

## 1. 개념 설명

### 1-1. 컨테이너와 이미지

| 용어 | 쉬운 설명 | 비유 |
|---|---|---|
| **이미지(Image)** | 프로그램 + 실행에 필요한 모든 것(라이브러리, 설정)을 묶은 "설치 파일" | 붕어빵 틀 |
| **컨테이너(Container)** | 이미지를 실제로 실행한 것. 서로 격리돼 있어 서로의 파일·프로세스를 못 봄 | 틀로 찍어낸 붕어빵 |
| **Dockerfile** | 이미지를 만드는 순서를 적은 레시피 | 붕어빵 틀 설계도 |
| **Docker Compose** | 여러 컨테이너를 한 파일(`docker-compose.yml`)로 한꺼번에 띄우는 도구 | 붕어빵 가게 운영 매뉴얼 |

이 프로젝트에서는 `infra/app/Dockerfile`로 만든 **같은 이미지 하나**를 `app1`, `app2`, `app3`
세 개의 컨테이너로 띄웁니다. 같은 틀에서 붕어빵 세 개를 찍은 셈입니다.

### 1-2. 전체 구성도

```
                    (사용자 브라우저 / k6 부하 테스트)
                                 │  :80
                     ┌───────────▼───────────┐
   frontend 네트워크  │     Nginx (LB)        │
   172.20.0.0/24     └───┬───────┬───────┬───┘
                         ▼       ▼       ▼
                       app1    app2    app3      ← 같은 이미지 3개
                         │       │       │
   backend 네트워크      └───────┼───────┘
   172.20.1.0/24                 ▼
                           PostgreSQL (db)

   monitoring 네트워크 172.20.2.0/24
   Prometheus ──(15초마다 /metrics 수집)──▶ app1~3, nginx-exporter, node-exporter, cAdvisor
   Grafana    ──(조회)──▶ Prometheus
```

### 1-3. 요청 하나가 흘러가는 길

사용자가 `GET /api/posts`(게시글 목록)를 요청하면:

1. 요청이 호스트의 80번 포트로 들어와 **Nginx**에 도착합니다. (외부에 열린 문은 Nginx 하나뿐)
2. Nginx는 `app1~3` 중 **현재 처리 중인 요청이 가장 적은** 인스턴스를 고릅니다 (`least_conn`).
3. 고른 App이 **PostgreSQL**에 SQL을 보내 게시글을 가져옵니다.
4. 결과(JSON)가 App → Nginx → 사용자 순서로 돌아갑니다.
5. 그동안 App은 "요청 수 +1, 걸린 시간 0.002초" 같은 숫자를 메모리에 쌓아 두고,
   **Prometheus**가 15초마다 와서 그 숫자를 가져갑니다.

### 1-4. 네트워크를 3개로 나눈 이유 — "필요한 사람만 그 방에 들어간다"

| 네트워크 | 들어가 있는 컨테이너 | 의미 |
|---|---|---|
| `frontend` | Nginx, App, nginx-exporter, k6 | 바깥 요청이 오가는 방 |
| `backend` | App, DB | **DB는 이 방에만 있음** → Nginx나 외부에서 DB에 직접 접근 불가 |
| `monitoring` | Prometheus, Grafana, 각 exporter, App, Nginx | 관측 데이터가 오가는 방 |

App은 세 방 모두에 들어가 있어서 "중간 다리" 역할을 합니다. DB 포트(5432)는 호스트에도 열지 않았기
때문에, 해커가 서버에 접속해도 DB에 곧장 붙을 수 없습니다. 이것을 **네트워크 분리(세그멘테이션)** 라고
부르며, 보안의 기본입니다.

> 💡 서브넷 `172.20.0.0/24` 읽는 법: 앞 24비트(`172.20.0`)가 고정이고 뒤 8비트만 바뀐다는 뜻 →
> `172.20.0.1` ~ `172.20.0.254`까지 약 254개 주소를 쓸 수 있습니다.

### 1-5. 로드밸런서(Load Balancer)가 하는 일

로드밸런서는 **손님을 여러 계산대에 나눠 보내는 안내원**입니다. 이 프로젝트의 설정
(`infra/nginx/conf.d/app.conf`)에서 핵심만 보면:

```nginx
upstream app_backend {
    least_conn;                                     # 가장 한가한 계산대로
    server app1:3000 max_fails=3 fail_timeout=10s;  # 10초 안에 3번 실패하면 10초간 제외
    ...
}
proxy_next_upstream error timeout http_502 ...;     # 실패하면 다른 계산대로 다시 보냄
proxy_next_upstream_tries 2;
```

- **분산**: 요청을 나눠서 한 인스턴스가 혼자 과부하되지 않게 합니다.
- **장애 우회**: `app2`가 죽으면 에러가 난 요청을 `app1`/`app3`로 다시 보내고,
  일정 시간 `app2`를 목록에서 뺍니다. 실제로 `scripts/failover-test/01-app-instance-failure.sh`로
  확인했습니다.
- **한계**: 에러는 감지하지만 "느리지만 살아 있는" 인스턴스는 못 걸러냅니다
  ([CPU 고갈 장애 리포트](../../incident-reports/2026-09-13-cpu-exhaustion-test.md)). 이건 인프라 트랙
  03편에서 개선합니다.

### 1-6. 헬스체크 두 종류 — liveness와 readiness

| 엔드포인트 | 질문 | DB가 죽었을 때 |
|---|---|---|
| `/health` (liveness) | "프로세스가 살아 있니?" | 200 OK — 앱 자체는 멀쩡하므로 재시작할 필요 없음 |
| `/ready` (readiness) | "지금 손님 받을 준비 됐니?" | 503 — DB가 없으니 일을 못 함 |

둘을 나누는 이유: DB 장애 때문에 App까지 재시작하면 DB가 돌아와도 App이 다시 뜨는 시간만큼
복구가 늦어집니다. "살아는 있지만 일은 못 하는 상태"를 구분해야 올바르게 대응할 수 있습니다.

### 1-7. 모니터링 — 숫자로 보는 서비스 상태

| 구성 요소 | 하는 일 |
|---|---|
| **App `/metrics`** | 요청 수(`http_requests_total`), 처리 시간(`http_request_duration_seconds`) 노출 |
| **nginx-exporter** | Nginx 연결 수 등을 Prometheus가 읽을 수 있는 형식으로 변환 |
| **node-exporter** | 서버(호스트) CPU·메모리·디스크 |
| **cAdvisor** | 컨테이너별 CPU·메모리 |
| **Prometheus** | 위의 숫자를 15초마다 **가져와서(pull)** 시간순으로 저장하는 DB |
| **Grafana** | Prometheus에 질문(PromQL)을 던져 그래프로 그려주는 화면 |

자주 쓰는 질문(PromQL) 예시:

```promql
# 최근 1분간 초당 요청 수 (인스턴스별)
sum by (instance) (rate(http_requests_total[1m]))

# 응답 시간 상위 95% (p95) — "100명 중 95명은 이 시간 안에 응답 받음"
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))
```

> 💡 **p95**를 쓰는 이유: 평균은 아주 느린 몇 건을 숨깁니다. p95는 "대부분의 사용자가 느끼는 최악"에
> 가까워서 서비스 품질 지표로 더 많이 씁니다.

---

## 2. 실습 — 직접 띄우고 확인하기

> Docker와 Docker Compose가 설치된 Linux/WSL/Mac에서 진행합니다.

```bash
# 1) 환경변수 파일 준비 (compose는 실행 위치 기준으로 .env를 찾으므로 infra/ 아래에)
cp .env.example infra/.env

# 2) 전체 스택 띄우기
cd infra
docker compose up -d --build
docker compose ps            # 모든 컨테이너가 Up (healthy) 인지 확인

# 3) 로드밸런싱 확인 — instance 값이 app1/app2/app3로 바뀌는지 본다
for i in $(seq 1 6); do curl -s localhost/ | grep -o '"instance":"[^"]*"'; done

# 4) API 호출
curl -s localhost/api/rooms
curl -s localhost/api/posts?limit=3

# 5) DB가 외부에서 안 보이는지 확인 (연결이 거부되어야 정상)
nc -zv localhost 5432

# 6) 모니터링 화면
#    Prometheus: http://localhost:9090  → Status > Targets 에서 모두 UP인지
#    Grafana:    http://localhost:3001  → App Overview 대시보드

# 7) 장애 체험: app2를 멈춰도 3)번 결과에서 요청이 실패하지 않는지
docker compose stop app2
for i in $(seq 1 6); do curl -s -o /dev/null -w "%{http_code}\n" localhost/; done
docker compose start app2
```

---

## 3. 이 저장소에서 이미 만든 것 (복습용 지도)

| 파일 | 역할 |
|---|---|
| `infra/docker-compose.yml` | 전체 컨테이너·네트워크·볼륨 정의 |
| `infra/nginx/conf.d/app.conf` | LB 규칙(least_conn, 실패 시 재시도), `/healthz`, `/nginx_status` |
| `infra/app/src/index.js` | `/health`, `/ready`, `/metrics` 와 공통 미들웨어 |
| `infra/app/src/routes.js` | 게시판·회의실 예약 API, 중복 예약 시 409 |
| `infra/db/init/*.sql` | 테이블 생성과 샘플 데이터 |
| `infra/monitoring/` | Prometheus 수집 대상, Grafana 데이터소스·대시보드 자동 등록 |
| `scripts/loadtest/` | k6 부하 테스트 (20 VU / 300 VU / 400 VU / 예약 경합) |
| `scripts/failover-test/` | 장애 주입 4종 |
| `docs/incident-reports/` | 실제로 겪은 문제 5건의 원인과 해결 기록 |

---

## 4. 확인 문제 / 면접 대비

스스로 소리 내어 설명해 보세요. 막히면 위 절을 다시 읽습니다.

1. DB를 `backend` 네트워크에만 둔 이유는? 호스트 포트를 열지 않은 이유는?
2. `least_conn`과 `round-robin`의 차이는? 사내 서비스에서 어떤 상황에 `least_conn`이 유리할까?
3. `/health`와 `/ready`를 하나로 합치면 DB 장애 때 어떤 문제가 생길까?
4. 300 VU 부하 테스트에서 82%가 실패했는데 응답 시간은 1ms였다. 왜 그랬고 어떻게 고쳤나?
   (힌트: [rate limit 장애 리포트](../../incident-reports/2026-09-13-ratelimit-503.md))
5. Prometheus는 데이터를 "가져오는(pull)" 방식이다. "보내는(push)" 방식과 비교해 장점 하나는?

---

## 다음 단계

- DevOps 트랙 01편: [로컬·개발 환경을 같은 방식으로 띄우기](../02-devops/01-dev-environment.md)
- 인프라 트랙 02편(예정): 알림 규칙 — 그래프를 사람이 보고 있지 않아도 장애를 알게 만들기
