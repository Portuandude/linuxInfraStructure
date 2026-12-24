# 11. Docker Compose: 앱과 DB를 함께 띄우기

## 이번에 배울 것
- 여러 컨테이너를 파일 하나로 관리하는 방법
- 컨테이너끼리 이름으로 통신하는 원리
- 데이터베이스 데이터와 비밀번호를 다루는 방법

---

## 1. 왜 필요한가

앱과 DB를 따로 `docker run`으로 켜면 옵션이 길어지고, 순서를 외워야 하고, 네트워크도 직접 이어야 합니다.
**Docker Compose**는 원하는 모습을 `compose.yml`에 적어 두고 `docker compose up -d` 한 번으로 만듭니다.

"어떻게 할지"가 아니라 **"어떤 모습이어야 하는지"** 를 적는 방식을 **선언형**이라고 합니다. Terraform과 쿠버네티스도 같은 생각입니다.

## 2. YAML 읽는 법

```yaml
services:            # 이름: 값
  app:               # 들여쓰기(빈칸 2개)로 "안에 들어 있음"을 나타냄
    image: nginx:1.30-alpine
    ports:
      - "8080:80"    # - 는 목록의 항목
```

**탭을 쓰면 안 되고** 빈칸만 씁니다. 오류의 대부분이 들여쓰기입니다.

## 3. 연습: 두 컨테이너가 이름으로 만나기

```bash
mkdir -p ~/ops-lab/11/demo && cd ~/ops-lab/11/demo
cat > compose.yml <<'EOF'
services:
  web:
    image: nginx:1.30-alpine
  client:
    image: nginx:1.30-alpine
    command: ["sleep", "300"]
EOF
docker compose up -d
docker compose ps
docker compose exec client wget -qO- http://web | head -n 4
docker compose down
```

`client`가 `http://web`으로 접속했습니다. Compose는 전용 네트워크를 만들고 **서비스 이름을 DNS 이름으로** 등록해 줍니다.

> 컨테이너 안에서 `localhost`는 **그 컨테이너 자신**입니다. 앱에서 DB를 `localhost:5432`로 찾으면 안 되고 `db:5432`로 찾아야 합니다.
> 가장 많이 하는 실수입니다.

| 명령 | 뜻 |
|---|---|
| `docker compose up -d` | 파일대로 만들고 켜기. 바뀐 것만 다시 만듦 |
| `docker compose ps` | 상태 |
| `docker compose logs -f app` | 로그 |
| `docker compose exec app sh` | 안에서 명령 실행 |
| `docker compose down` | 끄고 지우기. **볼륨은 남음** |
| `docker compose down -v` | ⚠️ 볼륨(DB 데이터)까지 지우기 |
| `docker compose config` | 변수가 채워진 최종 모습 확인 |

## 4. 데이터베이스 한 조각

우리 앱은 `DB_HOST`가 있으면 PostgreSQL에 방문 수를 저장합니다. 앱을 다시 켜도 숫자가 이어지게 됩니다.

SQL은 데이터베이스에 말하는 언어입니다. 지금은 읽을 줄만 알면 됩니다.

```text
SELECT n FROM visits;          -- visits 표에서 n을 보여 줘
```

**데이터베이스 포트를 밖으로 열지 않습니다.** 앱은 내부 네트워크로 접속하므로 `ports:`가 필요 없습니다.
인터넷에 열린 DB는 공격 대상 1순위입니다.

## 5. 비밀번호: .env

Compose는 같은 폴더의 `.env`를 자동으로 읽어 `${이름}` 자리에 채웁니다.

```text
DB_PASSWORD=...                     ← .env (Git에 올리지 않음)
${DB_PASSWORD}                      ← compose.yml
${DB_PASSWORD:?설명}                 ← 값이 없으면 "설명"을 보여 주고 멈춤 (추천)
```

대신 **`.env.example`** 에 이름만 적어 올려, 다른 사람이 무엇을 채워야 하는지 알게 합니다.

## 6. "켜졌다"와 "준비됐다"

DB는 켜진 뒤 준비하는 데 몇 초가 걸립니다. 그 전에 앱이 접속하면 실패합니다. DB에 헬스체크를 달고, 앱은 그것이 통과할 때까지 기다리게 합니다.

```yaml
  app:
    depends_on:
      db:
        condition: service_healthy
```

> 이것은 **처음 켤 때만** 도움이 됩니다. 운영 중에 DB가 잠깐 끊기는 것은 앱이 스스로 견뎌야 합니다.
> 우리 앱은 DB가 끊기면 죽지 않고 503을 답합니다.

---

## 한 줄 요약
Compose 파일은 "우리 서비스는 이런 모습"이라는 설계도다. 이름으로 통신하고, 데이터는 볼륨에, 비밀은 .env에.

➡️ [실습과제](lab.md)
