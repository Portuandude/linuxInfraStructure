# 12. 로드밸런싱과 장애 실험: 실습과제

> **상황:** 어제 앱이 죽어 10분 동안 서비스가 멈췄습니다. "한 대쯤 죽어도 괜찮게" 바꾸고, 정말 그런지 증명하세요.

## 과제 1. 세 대로 늘리기

`hello-ops/compose.yml`을 고치세요.

- `app`을 `app1`, `app2`, `app3`으로 나눈다. `INSTANCE`는 각자의 이름.
- `lb` 서비스(`nginx:1.30-alpine`)를 추가하고, **lb만** 8080번으로 연다.
- Nginx 설정은 `hello-ops/nginx/default.conf`에 두고 읽기 전용으로 연결한다. (컨테이너 안 위치: `/etc/nginx/conf.d/default.conf`)

`curl http://localhost:8080/version`을 여러 번 불러 `instance`가 바뀌면 성공입니다.

## 과제 2. 재는 도구 만들기

`hello-ops/scripts/loadcheck.sh`를 만드세요. `bash scripts/loadcheck.sh 100`처럼 부르면

- 100번 요청하고 `성공=.. 실패=..`를 출력한다.
- 어느 앱이 몇 번 답했는지 보여 준다.
- 실패가 있으면 종료 코드 1로 끝난다.

## 과제 3. 고장 내기

아래 두 실험을 하고 결과를 적으세요. **예상을 먼저 적고** 시작합니다.

1. 요청 200번을 보내는 중에 `app2`를 끈다.
2. 앱 세 대가 다 살아 있을 때 `db`를 끈다.

## 과제 4. 장애 보고서

실험 2를 실제 장애라고 생각하고 `hello-ops/docs/incidents/db-down.md`에 보고서를 쓰세요.
제목에 `영향`, `원인`, `재발 방지`가 들어가야 합니다.

## 과제 5. 커밋

지금까지 한 것을 커밋하세요.

## 자동 채점

모두 켜진 상태에서 채점하세요.

```text
bash ~/course/docs/bootcamp/check.sh 12
```

## 확인 문제

1. SPOF란 무엇이고, 지금 구성에 남아 있는 SPOF는 무엇인가요?
2. 스케일 아웃을 하려면 앱이 무상태여야 하는 이유는?
3. `proxy_next_upstream`이 있으면 `POST /결제` 같은 요청에서 조심할 점은?
4. 앱 한 대가 꺼지지는 않고 5초씩 느려졌습니다. 지금 설정으로 걸러질까요?
5. 앱을 끄자마자 실패가 몇 건 났다면 어떤 설정부터 보겠습니까?

---
---

# 정답

## 과제 1

```bash
cd ~/ops-lab/hello-ops
docker compose down
mkdir -p nginx scripts docs/incidents
cat > nginx/default.conf <<'EOF'
upstream hello {
    zone hello 64k;
    server app1:8000 max_fails=2 fail_timeout=5s;
    server app2:8000 max_fails=2 fail_timeout=5s;
    server app3:8000 max_fails=2 fail_timeout=5s;
}

server {
    listen 80;

    location / {
        proxy_pass http://hello;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_connect_timeout 1s;
        proxy_read_timeout 5s;
        proxy_next_upstream error timeout;
    }
}
EOF
cat > compose.yml <<'EOF'
x-app: &app
  image: hello-ops:0.1.0
  depends_on:
    db:
      condition: service_healthy
  restart: unless-stopped

x-app-env: &app-env
  DB_HOST: db
  DB_PASSWORD: ${DB_PASSWORD:?.env에 DB_PASSWORD를 적으세요}

services:
  lb:
    image: nginx:1.30-alpine
    ports:
      - "8080:80"
    volumes:
      - ./nginx/default.conf:/etc/nginx/conf.d/default.conf:ro
    depends_on:
      - app1
      - app2
      - app3
    restart: unless-stopped

  app1:
    <<: *app
    build:
      context: ./app
      args:
        APP_VERSION: "0.1.0"
    environment:
      <<: *app-env
      INSTANCE: app1

  app2:
    <<: *app
    environment:
      <<: *app-env
      INSTANCE: app2

  app3:
    <<: *app
    environment:
      <<: *app-env
      INSTANCE: app3

  db:
    image: postgres:18-alpine
    environment:
      POSTGRES_USER: hello
      POSTGRES_DB: hello
      POSTGRES_PASSWORD: ${DB_PASSWORD:?.env에 DB_PASSWORD를 적으세요}
    volumes:
      - db_data:/var/lib/postgresql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U hello -d hello"]
      interval: 3s
      timeout: 3s
      retries: 10
    restart: unless-stopped

volumes:
  db_data:
EOF
docker compose up -d --remove-orphans
sleep 3
for i in 1 2 3 4; do curl -s http://localhost:8080/version; done
```

`zone`은 Nginx의 여러 일꾼 프로세스가 순번을 함께 쓰게 합니다. 없으면 일꾼마다 따로 세어 같은 앱이 연달아 나올 수 있습니다.

이미지는 셋이 같으므로 `build`는 한 곳에만 적었습니다. `--remove-orphans`는 파일에서 사라진 옛 서비스(`app`)를 정리합니다.

## 과제 2

```bash
cat > scripts/loadcheck.sh <<'EOF'
#!/usr/bin/env bash
# 사용법: loadcheck.sh [횟수] [주소]
set -euo pipefail

count="${1:-100}"
url="${2:-http://localhost:8080/}"
ok=0
bad=0
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT

for _ in $(seq "$count"); do
  if curl -sf -m 5 "$url" >> "$tmp"; then
    ok=$((ok + 1))
  else
    bad=$((bad + 1))
  fi
done

echo "성공=$ok 실패=$bad"
grep -o '"instance": "[^"]*"' "$tmp" | sort | uniq -c || true
[ "$bad" -eq 0 ]
EOF
chmod +x scripts/loadcheck.sh
./scripts/loadcheck.sh 100
```

`curl -f`는 4xx, 5xx 응답을 실패로 처리합니다. `trap ... EXIT`는 어떻게 끝나든 임시 파일을 지웁니다.

## 과제 3

```bash
echo "실험 1: app2 끄기"
(sleep 1; docker compose stop app2) &
./scripts/loadcheck.sh 200
wait
docker compose start app2

echo "실험 2: db 끄기"
docker compose stop db
./scripts/loadcheck.sh 10 || echo "모두 실패했다"
docker compose start db
sleep 5
./scripts/loadcheck.sh 10
```

- 실험 1: 실패 0건이 정상입니다. 꺼진 앱으로 간 요청을 Nginx가 다른 앱에 다시 부탁했기 때문입니다. app2의 처리 횟수는 줄어 있습니다.
- 실험 2: 앱이 세 대여도 전부 503입니다. **DB가 단일 장애점**이기 때문입니다.

## 과제 4 (예시)

```bash
cat > docs/incidents/db-down.md <<'EOF'
# DB 중단으로 첫 화면 전체 실패 (실험)

- **무슨 일이:** DB 컨테이너가 멈춰 `/` 요청이 모두 503으로 실패했다.

## 영향
DB가 꺼진 동안 `/` 요청 10건 중 10건 실패. DB가 필요 없는 `/health`, `/version`은 정상이었다.

## 시간 순서
1. db 중단
2. loadcheck 실패 10건, 앱 로그에 `ERROR db` 확인
3. `docker compose start db`로 복구, loadcheck 실패 0건 확인

## 원인
앱은 세 대지만 DB는 한 대뿐인 단일 장애점이다.

## 재발 방지
- DB 중단을 바로 알 수 있게 알림을 만든다. (15단계)
- 복제본이 있는 DB 또는 관리형 DB를 검토한다.
- DB가 끊겨도 첫 화면은 방문 수 없이 보여 주도록 개발팀과 상의한다.
EOF
```

## 과제 5

```bash
git add .
git status --short
git commit -m "feat: 앱 3대 로드밸런싱과 장애 실험 기록"
```

## 확인 문제

1. 하나가 죽으면 전체가 멈추는 지점입니다. 지금은 `db`, `lb`, 그리고 모두가 올라가 있는 **내 PC 한 대**가 SPOF입니다.
2. 요청마다 다른 앱으로 갈 수 있기 때문입니다. 로그인 정보나 숫자가 한 앱의 메모리에만 있으면 다른 앱으로 갔을 때 사라집니다.
3. 첫 앱이 처리는 했는데 답만 못 보낸 경우, 다시 보내면 **결제가 두 번** 될 수 있습니다. 그래서 Nginx는 기본적으로 이미 보낸 POST를 다시 보내지 않습니다.
4. 5초 이상 답이 없으면 `proxy_read_timeout`에 걸려 실패로 치지만, 4초씩 느린 앱은 "성공"이라 걸러지지 않습니다. 응답 시간을 지켜보는 모니터링이 필요합니다. (15단계)
5. `proxy_next_upstream`이 있는지, `proxy_connect_timeout`이 너무 길지 않은지부터 봅니다.

🎉 여기까지 왔다면 이 저장소의 `infra/` 폴더(300인 서비스 구성)를 열어 보세요. 이제 대부분 읽힐 것입니다.

➡️ 다음: [13. CI](../13-ci/study.md)
