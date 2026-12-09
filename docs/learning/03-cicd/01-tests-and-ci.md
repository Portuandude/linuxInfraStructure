# [CI/CD 01] 테스트 코드와 GitHub Actions — PR마다 자동으로 검사하기

## 이번에 배울 것

- **CI(지속적 통합)** 가 무엇이고, 왜 사람이 아닌 기계가 검사해야 하는지
- 단위 테스트와 통합 테스트의 차이, 그리고 테스트하기 쉬운 코드 구조
- GitHub Actions 워크플로 파일 읽는 법 (트리거, 잡, 스텝, 서비스 컨테이너)

---

## 1. 개념 설명

### 1-1. CI / CD 용어

| 용어 | 뜻 | 이 저장소에서 |
|---|---|---|
| **CI** (Continuous Integration, 지속적 통합) | 코드를 합치기 **전에** 자동으로 빌드·테스트해서 문제를 일찍 발견 | 이번 편: PR마다 테스트 + 이미지 빌드 |
| **CD** (Continuous Delivery/Deployment, 지속적 배포) | 검사를 통과한 코드를 자동으로 배포 가능한 상태로 만들거나 실제 배포 | 다음 편: 이미지 레지스트리 푸시, 배포·롤백 |

비유: CI는 **공장 출고 전 품질 검사 라인**입니다. 사람이 매번 "혹시 깨진 데 없나" 확인하면
빠뜨리기 마련이지만, 검사 라인은 지치지도 않고 매번 같은 항목을 검사합니다.

### 1-2. 테스트의 종류

```
          ▲  느림·비쌈·현실적
         ╱ ╲      E2E 테스트 (브라우저로 실제 사용 흉내)  ← 이 저장소는 k6 부하 테스트가 비슷한 역할
        ╱───╲
       ╱통합 ╲    통합 테스트 (App + 실제 DB)            ← test/integration.test.js
      ╱───────╲
     ╱  단위   ╲  단위 테스트 (DB 없이 함수·API 하나씩)    ← test/unit.test.js
    ╱───────────╲ 빠름·싸고·많이
```

이걸 **테스트 피라미드**라고 부릅니다. 빠른 단위 테스트를 많이, 느린 통합 테스트는 꼭 필요한 것만.

| | 단위 테스트 | 통합 테스트 |
|---|---|---|
| 필요한 것 | Node만 | Node + PostgreSQL |
| 속도 | 0.2초 | 1~2초 (+ DB 준비 시간) |
| 잡아내는 것 | 입력값 검사, 헬스체크, 메트릭 노출 | SQL 오류, DB 제약조건(중복 예약 409) |

### 1-3. 테스트하기 쉬운 코드 — app과 server 나누기

전에는 `index.js` 하나가 "앱 정의 + 포트 3000 열기"를 같이 했습니다. 테스트에서 이 파일을
불러오면 포트 3000이 열려 버려서, 다른 프로그램과 충돌하거나 테스트가 끝나도 프로세스가 안 끝납니다.

```
src/app.js   ← 라우트·미들웨어만 정의하고 module.exports = app
src/index.js ← app을 불러와 app.listen(3000)   (Docker에서 실행되는 진입점, 변경 없음)
test/*.js    ← app을 불러와 app.listen(0)       (0 = 운영체제가 빈 포트 아무거나 배정)
```

> 💡 "실행"과 "정의"를 분리하는 것은 테스트뿐 아니라 재사용에도 좋은 습관입니다.

### 1-4. 테스트 코드 읽는 법 (Node 내장 `node:test`)

```js
test("GET /ready 는 DB가 없으면 503 (readiness)", async () => {
  const res = await request("/ready");   // 1. 행동 (Act)
  assert.equal(res.status, 503);         // 2. 확인 (Assert): 다르면 테스트 실패
});
```

- 별도 라이브러리(Jest, Mocha) 없이 Node 18+에 들어 있는 `node:test`와 `assert`를 썼습니다.
  설치할 게 적을수록 CI도 빠르고 단순해집니다.
- 단위 테스트는 DB 주소를 일부러 **아무도 없는 포트(1번)** 로 줍니다. 그래서 DB 장애 상황에서
  `/health`는 200, `/ready`는 503이 나오는지(인프라 01편의 liveness/readiness)를 자동으로 확인합니다.
- 통합 테스트는 자신이 만든 게시글·예약을 끝나고 지웁니다(`after`). 몇 번을 돌려도 같은 결과가
  나와야 좋은 테스트입니다.

### 1-5. GitHub Actions 구조

```
워크플로(.github/workflows/ci.yml)
 ├─ on: 언제 실행? → PR을 열거나 수정할 때, develop/main에 push할 때
 └─ jobs: 무엇을? (잡끼리는 서로 다른 가상 머신에서 "동시에" 실행)
     ├─ app-test     : Node 설치 → npm ci → 단위 테스트 → DB 적재 → 통합 테스트
     │    └─ services: postgres  ← 잡 옆에 DB 컨테이너를 붙여 줌
     └─ infra-check  : compose 문법 검사 → App/Nginx 이미지 빌드 → 컨테이너 띄워 /health 확인
```

| 키워드 | 뜻 |
|---|---|
| `runs-on: ubuntu-latest` | GitHub이 빌려주는 깨끗한 Ubuntu 가상 머신에서 실행 |
| `steps` | 위에서부터 순서대로 실행. 하나라도 실패(종료 코드 ≠ 0)하면 그 잡은 ❌ |
| `uses: actions/checkout@v7` | 남이 만든 동작(Action)을 가져다 씀 — 여기선 "저장소 코드 내려받기" |
| `run:` | 셸 명령을 직접 실행 |
| `services:` | 잡이 도는 동안 함께 띄울 컨테이너 (DB, Redis 등) |
| `concurrency` | 같은 브랜치에 연달아 push하면 앞의 실행을 취소 → 시간·자원 절약 |
| `permissions: contents: read` | 이 워크플로는 코드를 읽기만 함 (최소 권한 원칙) |

**같은 파일 재사용이 핵심:** CI는 DB를 만들 때 compose가 쓰는 `infra/db/init/*.sql`을 그대로 읽고,
Node 버전도 Dockerfile과 같은 24를 씁니다. CI 전용 설정을 따로 만들면 "CI에선 되는데 운영에선 안 됨"
문제가 다시 생깁니다(DevOps 01편과 같은 원리).

---

## 2. 실습

```bash
# 1) 단위 테스트 — Node만 있으면 됨
make test                         # 또는: cd infra/app && npm ci && npm test

# 2) 통합 테스트 — 개발 모드 DB를 띄우고 실행
make dev-core
make test-int
#   infra/.env 에서 비밀번호를 바꿨다면:  PGPASSWORD=바꾼값 make test-int

# 3) 일부러 실패시켜 보기 — 테스트가 진짜 지켜주는지 확인
#    routes.js 에서 중복 예약 시 409 대신 400을 돌려주도록 바꾸고 make test-int
#    → "같은 회의실·겹치는 시간 예약은 409로 막힌다" 가 not ok 로 바뀌는 것을 확인한 뒤 되돌리기

# 4) GitHub에서 보기
#    브랜치를 push하고 PR을 열면 PR 화면 아래 "Checks"에 CI / app-test, CI / infra-check 가 뜸
#    저장소 상단 Actions 탭 → 실행 하나 클릭 → 각 스텝 로그 펼쳐 보기
```

---

## 3. 이 저장소에서 실제로 만든 것

| 파일 | 내용 |
|---|---|
| `infra/app/src/app.js` (신규) | 기존 `index.js`에서 앱 정의 부분을 옮김. 동작 변경 없음 |
| `infra/app/src/index.js` | `app.listen()`만 남김 |
| `infra/app/test/unit.test.js` (신규) | 7개: `/health`·`/ready`(DB 장애 시)·`/`·`/metrics`·404·입력값 검사 2종 |
| `infra/app/test/integration.test.js` (신규) | 5개: `/ready`, 회의실 목록, 글 작성→조회수 증가, 없는 글 404, **중복 예약 409와 연속 예약 허용** |
| `infra/app/package.json` | `test`, `test:integration` 스크립트 |
| `.github/workflows/ci.yml` (신규) | `app-test`, `infra-check` 두 잡 |
| `Makefile` | `make test`, `make test-int` 추가 |

**설계 판단 기록**

- 통합 테스트용 DB를 따로 만들지 않고 GitHub Actions의 `services`를 쓴 이유: 테스트마다 깨끗한 DB가
  새로 생기고, 잡이 끝나면 자동으로 사라집니다. 이전 실행의 데이터가 남아 결과를 흔드는 일이 없습니다.
- 이미지 빌드만 하지 않고 컨테이너를 띄워 `/health`까지 부르는 이유(스모크 테스트): 빌드는 성공해도
  실행하자마자 죽는 이미지(예: 파일 복사 누락)를 잡기 위해서입니다.
- 중복 예약 테스트에 "끝나는 시각에 바로 이어 시작하는 예약은 허용"을 넣은 이유: 10:00~11:00 다음
  11:00~12:00 회의는 정상인데, 제약조건을 잘못 바꾸면 이것까지 막힐 수 있습니다. **막아야 할 것과
  허용해야 할 것을 둘 다** 테스트해야 합니다.

---

## 4. 확인 문제 / 면접 대비

1. CI와 CD의 차이를 한 문장씩으로 설명해 보라.
2. 단위 테스트와 통합 테스트를 이 저장소 예시로 하나씩 들어 보라. 왜 둘 다 필요한가?
3. `app.js`와 `index.js`를 나눈 이유는? `app.listen(0)`의 0은 무슨 뜻인가?
4. 테스트가 만든 데이터를 지우지 않으면 어떤 문제가 생길 수 있나?
5. CI에서 DB 스키마를 별도 파일로 만들지 않고 `infra/db/init/*.sql`을 그대로 쓴 이유는?
6. 워크플로에 `permissions: contents: read`를 적은 이유는? (힌트: 최소 권한 원칙, 공급망 공격)

---

## 다음 단계

- CI/CD 02편(예정): PR이 CI를 통과해야만 merge 되도록 **브랜치 보호 규칙** 걸기
- CI/CD 03편(예정): 이미지를 GHCR(GitHub 컨테이너 레지스트리)에 버전 태그로 올리기
- CI/CD 04편(예정): 배포 자동화와 **실패 시 롤백 런북**
