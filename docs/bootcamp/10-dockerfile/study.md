# 10. Dockerfile: 내 이미지 만들기

## 이번에 배울 것
- 내 앱을 이미지로 만드는 방법
- 빠르게 다시 만들어지고, 작고, 안전한 이미지의 조건
- 버전 태그 붙이기

---

## 1. Dockerfile은 조리법

8단계에서 손으로 한 일(파이썬 준비 → 파일 복사 → 실행)을 글로 적은 것이 **Dockerfile**입니다.

```bash
mkdir -p ~/ops-lab/10/first && cd ~/ops-lab/10/first
cp ~/ops-lab/hello-ops/app/app.py .
cat > Dockerfile <<'EOF'
FROM python:3.13-slim
WORKDIR /app
COPY app.py .
CMD ["python", "app.py"]
EOF
docker build -t first:1 .
docker run -d --name first -p 8011:8000 first:1
sleep 1
curl http://localhost:8011/
docker rm -f first
```

| 명령 | 뜻 |
|---|---|
| `FROM` | 바탕 이미지. 여기서 시작 |
| `WORKDIR` | 이후 작업할 폴더 |
| `COPY` | 내 파일을 이미지 안으로 |
| `RUN` | **만들 때** 실행 (설치 등) |
| `ENV` | 환경변수 |
| `USER` | 이후 이 계정으로 실행 |
| `EXPOSE` | 쓰는 포트를 알리는 **메모**. 실제로 열지는 않음 (`-p`가 엶) |
| `CMD` | **켤 때** 실행할 명령 |

`docker build -t 이름:태그 .`의 마지막 `.`은 "이 폴더를 재료로"라는 뜻입니다. 빼먹기 쉽습니다.

## 2. 층(레이어)과 순서

이미지는 한 줄 한 줄이 **층**으로 쌓입니다. 바뀌지 않은 층은 저장해 둔 것을 다시 씁니다.
**어느 층이 바뀌면 그 위층은 전부 다시 만듭니다.**

```text
나쁜 순서                         좋은 순서
COPY . .          ← 자주 바뀜      COPY requirements.txt .   ← 드물게 바뀜
RUN pip install   ← 매번 다시      RUN pip install           ← 저장해 둔 것 사용
                                  COPY app.py .             ← 자주 바뀜
```

코드 한 글자를 고칠 때마다 설치를 다시 기다리지 않으려면 **드물게 바뀌는 것을 위에** 둡니다.

## 3. 안전하게: root로 돌리지 않기

아무것도 안 적으면 컨테이너는 root로 돕니다. 전용 계정을 만들어 바꿉니다.

```text
RUN useradd --system --no-create-home appuser
USER appuser
```

**비밀번호를 이미지에 넣지 않습니다.** `COPY .env`나 `ENV PASSWORD=...`로 넣으면 이미지를 받은 사람 누구나 꺼내 볼 수 있습니다.
비밀은 켤 때 환경변수로 줍니다.

## 4. 작게: .dockerignore

`.dockerignore`에 적은 파일은 재료에서 빠집니다. 이미지가 작아지고 비밀이 섞이는 사고도 막습니다.

```text
__pycache__/
test_*.py
.env
Dockerfile
```

## 5. 살아 있는지 알리기: HEALTHCHECK

프로세스는 켜져 있는데 답을 못 하는 상태가 있습니다. Docker가 정기적으로 물어보게 합니다.

```text
HEALTHCHECK --interval=5s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
```

`docker ps`의 STATUS에 `(healthy)` 또는 `(unhealthy)`로 나옵니다.
단, Docker 혼자서는 unhealthy인 컨테이너를 **다시 켜 주지 않습니다.** 표시만 합니다.

## 6. 버전 태그

`hello-ops:0.1.0`처럼 붙입니다. 흔히 쓰는 규칙은 `큰변화.기능추가.버그수정`입니다. (유의적 버전)

**한 번 쓴 태그에 다른 내용을 덮어쓰지 않습니다.** "0.1.0으로 되돌려"라고 했을 때 모두가 같은 것을 떠올려야 하기 때문입니다.

이미지 안에 버전을 새기려면 만들 때 값을 넘기는 `ARG`를 씁니다.

```text
ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION
```

```text
docker build --build-arg APP_VERSION=0.1.0 -t hello-ops:0.1.0 .
```

## 7. 끄는 신호 받기

`CMD ["python", "app.py"]`처럼 **대괄호**로 적으면 앱이 종료 신호(SIGTERM)를 직접 받습니다.
`CMD python app.py`로 적으면 셸이 사이에 끼어 신호가 앱까지 가지 않을 수 있습니다. 그러면 `docker stop`이 10초를 기다리다 강제로 끕니다.

---

## 한 줄 요약
좋은 이미지는 드물게 바뀌는 것이 위에 있고, 작고, root가 아니고, 비밀이 없고, 버전이 분명하다.

➡️ [실습과제](lab.md)
