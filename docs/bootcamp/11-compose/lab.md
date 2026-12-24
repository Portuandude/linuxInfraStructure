# 11. Compose: 실습과제

> **상황:** 방문 수가 배포할 때마다 0으로 돌아가 기획팀이 화가 났습니다. DB를 붙이고 명령 하나로 켜지게 하세요.

## 과제 1. compose.yml 쓰기

`~/ops-lab/hello-ops/compose.yml`을 만드세요.

| 서비스 | 조건 |
|---|---|
| `app` | `app/` 폴더로 만든 `hello-ops:0.1.0` 이미지. 내 PC **8080번**으로 연다. `DB_HOST=db`. DB가 준비된 뒤 켜진다 |
| `db` | `postgres:18-alpine`. 사용자와 DB 이름은 `hello`. 데이터는 볼륨 `db_data`. 헬스체크 있음. **밖으로 포트를 열지 않는다** |

- 비밀번호는 `.env`의 `DB_PASSWORD`를 쓰고, 비어 있으면 오류로 멈추게 한다.
- 둘 다 죽으면 다시 켜지게 한다.

<details><summary>힌트</summary>

- 준비 확인 명령: `pg_isready -U hello -d hello`
- **PostgreSQL 18 이미지의 볼륨 위치는 `/var/lib/postgresql`** 입니다. 17까지의 글에 나오는 `/var/lib/postgresql/data`와 다릅니다.
- 앱이 읽는 환경변수: `DB_HOST`, `DB_USER`(기본 hello), `DB_PASSWORD`, `DB_NAME`(기본 hello)
</details>

## 과제 2. 데이터가 이어지는지 증명하기

1. `http://localhost:8080/`을 세 번 부르고 `visits` 숫자를 본다.
2. `docker compose down` 후 다시 `up -d`한다.
3. 다시 불러 숫자가 **이어지는지** 확인하고, `~/ops-lab/11/persist.txt`에 `before=숫자`, `after=숫자`로 적는다.

## 과제 3. DB가 죽으면?

DB만 끄고(`docker compose stop db`) `/`와 `/health`를 각각 불러 보세요. 무엇이 다르고 왜 그럴까요?
런북에 "503이 나올 때" 항목을 추가하고 DB를 다시 켭니다.

## 과제 4. 커밋

`compose.yml`과 `.env.example`을 커밋하세요. `.env.example`에는 진짜 비밀번호를 넣지 않습니다.

## 자동 채점

서비스가 켜진 상태에서 채점하세요.

```text
bash ~/course/docs/bootcamp/check.sh 11
```

## 확인 문제

1. 앱 컨테이너에서 DB를 `localhost`로 접속하면 왜 안 되나요?
2. `down`과 `down -v`의 차이는?
3. DB 포트를 밖으로 열지 않는 이유는?
4. `depends_on`만 쓰고 헬스체크가 없으면 어떤 문제가 생길 수 있나요?
5. `.env`는 올리지 않고 `.env.example`은 올리는 이유는?

---
---

# 정답

## 과제 1

```bash
cd ~/ops-lab/hello-ops
cat > compose.yml <<'EOF'
services:
  app:
    build:
      context: ./app
      args:
        APP_VERSION: "0.1.0"
    image: hello-ops:0.1.0
    ports:
      - "8080:8000"
    environment:
      INSTANCE: app
      DB_HOST: db
      DB_PASSWORD: ${DB_PASSWORD:?.env에 DB_PASSWORD를 적으세요}
    depends_on:
      db:
        condition: service_healthy
    restart: unless-stopped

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
docker compose up -d --build
docker compose ps
```

> 비밀번호는 **볼륨이 처음 만들어질 때만** 적용됩니다. 나중에 `.env`만 바꾸면 앱이 `password authentication failed`로 실패합니다.
> 연습 중이라 데이터를 버려도 된다면 `docker compose down -v` 후 다시 켜면 됩니다.

## 과제 2

```bash
mkdir -p ~/ops-lab/11
sleep 2
for i in 1 2 3; do curl -s http://localhost:8080/; done
echo "before=$(curl -s http://localhost:8080/ | grep -o '"visits": [0-9]*' | grep -o '[0-9]*')" > ~/ops-lab/11/persist.txt
docker compose down
docker compose up -d
sleep 2
echo "after=$(curl -s http://localhost:8080/ | grep -o '"visits": [0-9]*' | grep -o '[0-9]*')" >> ~/ops-lab/11/persist.txt
cat ~/ops-lab/11/persist.txt
```

## 과제 3

```bash
docker compose stop db
curl -i http://localhost:8080/
curl -i http://localhost:8080/health
docker compose logs --tail 5 app
cat >> docs/runbook.md <<'EOF'

## 503이 나올 때
1. `/health`가 200이면 앱은 살아 있고 DB 연결 문제다.
2. `docker compose ps`로 db 상태를 본다.
3. `docker compose logs --tail 50 db`에서 꺼진 이유를 찾는다.
4. `docker compose start db` 후 `/`가 200인지 확인한다.
EOF
docker compose start db
sleep 5
docker compose ps
```

`/`는 DB가 필요해서 503이고, `/health`는 "앱 자체가 살아 있나"만 답하므로 200입니다.
둘을 나누는 이유는 DB가 잠깐 끊겼다고 멀쩡한 앱까지 죽은 것으로 보고 다시 켜면 상황이 더 나빠지기 때문입니다.

## 과제 4

```bash
echo "DB_PASSWORD=여기에_비밀번호를_정해서_적으세요" > .env.example
git add compose.yml .env.example docs
git status --short
git commit -m "feat: 앱과 PostgreSQL을 Compose로 구성"
```

## 확인 문제

1. 컨테이너 안의 `localhost`는 그 컨테이너 자신입니다. DB는 다른 컨테이너이므로 서비스 이름 `db`로 찾아야 합니다.
2. `down`은 컨테이너와 네트워크만 지우고, `-v`는 볼륨까지 지워 DB 데이터가 사라집니다.
3. 앱은 내부 네트워크로 접속하므로 열 필요가 없고, 열면 공격받을 길만 늘어납니다.
4. DB 컨테이너가 "켜지기만" 하면 앱이 시작되어, 아직 준비 중인 DB에 접속하다 실패할 수 있습니다.
5. 비밀은 숨기되, 어떤 값을 채워야 하는지는 함께 일하는 사람이 알아야 하기 때문입니다.

➡️ 다음: [12. 로드밸런싱과 장애 실험](../12-load-balancing/study.md)
