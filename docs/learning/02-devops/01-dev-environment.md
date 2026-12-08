# [DevOps 01] 로컬·개발 환경을 같은 방식으로 띄우기 — dev 오버레이 + Makefile

## 이번에 배울 것

- "내 PC에서는 되는데 서버에서는 안 돼요" 문제가 왜 생기고, 컨테이너가 이걸 어떻게 줄이는지
- Compose **오버레이(override) 파일**로 운영 설정은 그대로 두고 개발할 때만 일부를 바꾸는 법
- `Makefile`로 긴 명령을 팀 공통의 짧은 명령으로 만드는 법

---

## 1. 개념 설명

### 1-1. 환경 차이 문제

개발자 A의 노트북에는 Node 22, 서버에는 Node 18이 깔려 있다면? 같은 코드라도 결과가 달라질 수
있습니다. 라이브러리 버전, OS, 환경변수, DB 버전까지 다 맞추기는 사람 손으로는 거의 불가능합니다.

**컨테이너의 답:** "실행 환경 자체를 이미지로 묶어서 어디서나 똑같이 실행하자."
이 프로젝트의 App 이미지(`infra/app/Dockerfile`)는 `node:24-alpine` 위에서 돌기 때문에,
내 PC에 Node가 몇 버전이 깔려 있든 상관없습니다.

### 1-2. 그래도 개발할 때는 다른 게 필요하다

| 필요 | 운영 | 개발 |
|---|---|---|
| 코드 반영 | 이미지를 새로 빌드해서 교체 (안전) | 저장하면 **바로** 반영되면 좋겠다 |
| DB 접근 | 외부 차단 (보안) | DBeaver/psql로 직접 보고 싶다 |
| 로그 수준 | 필요한 만큼만 | 자세하게 |

그렇다고 `docker-compose.yml`을 복사해 `docker-compose-dev.yml`을 따로 만들면, 한쪽만 고치고
다른 쪽을 잊는 순간 두 환경이 어긋납니다. 그래서 **차이점만 적은 파일을 위에 겹쳐** 씁니다.

### 1-3. Compose 오버레이 — 투명 필름 겹치기

```
docker compose -f docker-compose.yml -f docker-compose.dev.yml up
                 └─ 기본 (운영과 동일) ─┘   └─ 개발용 차이만 ─┘
```

뒤에 오는 파일이 앞 파일의 같은 항목을 **덮어쓰거나(command 등) 추가**(volumes, ports, environment 등)
합니다. 투명 필름에 수정 사항만 그려서 원본 위에 올리는 것과 같습니다.

규칙 요약:
- 단일 값(`command`, `image`)은 **교체**
- 목록·맵(`ports`, `volumes`, `environment`)은 **합치기**
- 결과가 헷갈리면 `docker compose ... config`로 최종 모습을 출력해 확인 (`make config`)

### 1-4. 바인드 마운트(bind mount)와 자동 재시작

```yaml
volumes:
  - ./app/src:/usr/src/app/src:ro    # 호스트 폴더 : 컨테이너 폴더 : 읽기 전용
command: ["node", "--watch", "src/index.js"]
```

- **바인드 마운트**: 내 PC의 `infra/app/src` 폴더를 컨테이너 안에 "창문"처럼 연결합니다.
  복사가 아니라 연결이라서, PC에서 저장하면 컨테이너 안 파일도 즉시 바뀝니다.
- `:ro`(read-only): 컨테이너가 내 소스 파일을 실수로 바꾸지 못하게 막습니다.
- **`node --watch`**: 파일이 바뀌면 Node 프로세스를 스스로 재시작합니다 (Node 18.11+ 내장 기능,
  예전에 쓰던 `nodemon`이 필요 없음).
- `node_modules`는 마운트하지 않았습니다. 이미지 안에 설치된 것을 그대로 써서, 내 PC의 OS
  (Windows/Mac)와 컨테이너(Linux)의 차이로 생기는 라이브러리 문제를 피합니다.

### 1-5. Makefile — 팀 공통 단축키

`make`는 원래 C 프로그램 빌드 도구지만, 지금은 "자주 쓰는 명령 모음집"으로 널리 씁니다.

```makefile
dev: env ## 개발 모드로 전체 스택 기동
	cd infra && docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build
```

- `dev:` → 명령 이름(타깃). `make dev`로 실행
- `env` → **먼저 실행할 타깃**(의존성). `.env`가 없으면 자동으로 만들어 줌
- 들여쓰기는 반드시 **탭(Tab)** 문자 (스페이스면 에러)
- `## 설명` → `make help`가 이 부분을 읽어 목록을 보여줌

장점: 새로 온 팀원도, 3주 뒤의 나도, 나중에 만들 CI(GitHub Actions)도 **같은 명령**을 씁니다.
"어떻게 띄우더라?"를 README 뒤질 필요 없이 `make help` 한 번이면 됩니다.

---

## 2. 실습

```bash
# 0) 명령 목록 보기
make help

# 1) 개발 모드 기동 (infra/.env가 없으면 자동 생성)
make dev            # 모니터링까지 전부
make dev-core       # PC가 무거우면 Nginx·App·DB만

# 2) 잘 떴는지 점검
make ps
make check          # instance가 app1/2/3로 바뀌고 ready: 200 이면 정상

# 3) 코드 수정이 바로 반영되는지 체험
#    infra/app/src/index.js 의 환영 문구를 바꾸고 저장한 뒤:
make logs           # "app listening" 이 다시 찍히는 것 확인 (Ctrl+C로 빠져나오기)
curl -s localhost/  # 바뀐 문구가 나오면 성공 — 이미지 재빌드 없이 반영됨

# 4) DB 직접 접속 (개발 모드에서만 가능)
psql -h 127.0.0.1 -U app_user -d company_service    # 비밀번호: infra/.env 의 POSTGRES_PASSWORD

# 5) 운영 모드와 비교
make down
make up
psql -h 127.0.0.1 -U app_user -d company_service    # 이번엔 연결 거부 → 운영 설정은 그대로라는 증거

# 6) 오버레이가 실제로 무엇을 바꿨는지 보기
make config | less
```

> ⚠️ Windows(Docker Desktop)에서 프로젝트가 `C:\` 아래에 있으면 파일 변경 알림이 컨테이너로
> 잘 전달되지 않아 `--watch`가 반응하지 않을 수 있습니다. WSL2 안(`~/` 아래)에 저장소를 두면 해결됩니다.

---

## 3. 이 저장소에서 실제로 만든 것

| 파일 | 내용 | 이유 |
|---|---|---|
| `infra/docker-compose.dev.yml` (신규) | App 3개에 소스 마운트 + `node --watch`, `NODE_ENV=development`, DB 포트 `127.0.0.1:5432` 개방 | 운영 파일을 건드리지 않고 개발 편의만 추가 |
| `Makefile` (신규) | `help / env / up / dev / dev-core / down / ps / logs / config / check / clean / loadtest` | 로컬·서버·CI가 같은 명령을 쓰도록 |

**설계 판단 기록**

- DB 포트를 `0.0.0.0`이 아닌 `127.0.0.1`에만 연 이유: 같은 와이파이의 다른 기기에서
  내 개발 DB에 접속하는 것을 막기 위해서입니다. 개발 환경이라도 열어 두는 범위는 최소로.
- App 3개 모두에 마운트를 건 이유: 하나만 바꾸면 LB가 요청을 나눠 보낼 때 "새 코드/옛 코드"
  응답이 섞여서 디버깅이 더 어려워집니다.
- `clean`(볼륨 삭제)을 `down`과 분리한 이유: DB 데이터를 실수로 날리지 않도록 위험한 명령은
  이름부터 다르게.

---

## 4. 확인 문제 / 면접 대비

1. 개발용 compose 파일을 "통째로 복사"하지 않고 오버레이로 만든 이유는?
2. `-f a.yml -f b.yml` 에서 `command`와 `ports`는 각각 어떻게 합쳐지나?
3. 바인드 마운트와 named volume(`db_data`)의 차이는? 각각 언제 쓰나?
4. 개발 모드에서 DB 포트를 열 때 `127.0.0.1:`을 붙인 이유는?
5. "로컬과 개발 서버를 같은 방식으로 실행한다"는 말을 이 저장소 기준으로 설명해 보라.
   (힌트: 같은 이미지, 같은 compose 파일, 다른 것은 `.env`와 오버레이 한 장뿐)

---

## 다음 단계

- DevOps 02편(예정): 설정·비밀값 관리 — `.env`를 환경별로 나누고 비밀번호를 저장소에 남기지 않기
- CI/CD 01편(예정): 테스트 코드 작성 → 그다음 GitHub Actions에서 `make` 명령을 그대로 재사용
