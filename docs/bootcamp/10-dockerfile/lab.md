# 10. Dockerfile: 실습과제

> **상황:** 8단계의 손 배포는 이제 그만입니다. `hello-ops`를 어디서나 똑같이 도는 이미지로 만드세요.

## 과제 1. Dockerfile 쓰기

`~/ops-lab/hello-ops/app/Dockerfile`을 만드세요.

- 바탕은 `python:3.13-slim`
- `requirements.txt`를 먼저 복사해 설치하고, 그다음 `app.py`를 복사한다.
- root가 아닌 계정으로 실행한다.
- `/health`를 확인하는 HEALTHCHECK가 있다.
- `APP_VERSION`을 만들 때 받아 이미지에 새긴다.

## 과제 2. .dockerignore

테스트 파일(`test_app.py`), `.env`, `__pycache__/`가 이미지에 들어가지 않게 하세요.

## 과제 3. 만들고 켜기

`hello-ops:0.1.0`으로 만들고, 이름 `hello10`, 내 PC의 **8010번**으로 켜세요.
`/version`이 `0.1.0`이라고 답하고 `docker ps`에 `(healthy)`가 보여야 합니다.

## 과제 4. 캐시 눈으로 보기

`app.py`에 주석 한 줄을 더하고 다시 만들어 보세요. 출력에서 `CACHED`라고 나온 단계는 어디인가요?
그 답을 `~/ops-lab/10/cache.txt`에 적으세요. 확인했으면 주석은 되돌립니다. (`git restore app/app.py`)

## 과제 5. 커밋

`Dockerfile`과 `.dockerignore`를 커밋하세요.

## 자동 채점

```text
bash ~/course/docs/bootcamp/check.sh 10
```

채점이 끝나면 `docker rm -f hello10`. **이미지 `hello-ops:0.1.0`은 지우지 마세요.** 다음 단계에서 씁니다.

## 확인 문제

1. `RUN`과 `CMD`의 차이는?
2. `COPY requirements.txt`를 `COPY app.py`보다 먼저 쓰는 이유는?
3. 이미지에 비밀번호를 넣었다가 다음 줄에서 지웠습니다. 안전할까요?
4. 이미지 크기를 줄이면 좋은 점은?
5. 컨테이너 상태가 `unhealthy`입니다. 무엇부터 보겠습니까?

---
---

# 정답

## 과제 1과 2

```bash
cd ~/ops-lab/hello-ops/app
cat > Dockerfile <<'EOF'
FROM python:3.13-slim

WORKDIR /app

# 드물게 바뀌는 것부터: 코드만 고치면 설치 단계는 다시 하지 않는다
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# root가 아닌 전용 계정
RUN useradd --system --no-create-home appuser

COPY app.py .

ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION PORT=8000

USER appuser
EXPOSE 8000

HEALTHCHECK --interval=5s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["python", "app.py"]
EOF
cat > .dockerignore <<'EOF'
__pycache__/
test_*.py
.env
Dockerfile
.dockerignore
EOF
```

`COPY . .` 대신 필요한 파일만 적어 복사하면 엉뚱한 파일이 섞일 일이 더 줄어듭니다.

## 과제 3

```bash
docker build --build-arg APP_VERSION=0.1.0 -t hello-ops:0.1.0 .
docker run -d --name hello10 -p 8010:8000 hello-ops:0.1.0
sleep 8
curl http://localhost:8010/version
docker ps --filter name=hello10
docker exec hello10 whoami
```

## 과제 4

```bash
mkdir -p ~/ops-lab/10
echo "# cache test" >> app.py
docker build --progress=plain -t hello-ops:cache-test . 2>&1 | grep -B1 CACHED
git restore app.py
docker rmi hello-ops:cache-test
echo "requirements 복사와 pip install, 계정 만들기까지는 CACHED였고 app.py 복사부터 다시 만들었다." > ~/ops-lab/10/cache.txt
```

## 과제 5

```bash
cd ~/ops-lab/hello-ops
git add app/Dockerfile app/.dockerignore
git commit -m "feat: hello-ops 이미지 추가"
```

## 확인 문제

1. `RUN`은 이미지를 **만들 때** 실행되어 결과가 이미지에 남습니다. `CMD`는 컨테이너를 **켤 때** 실행됩니다.
2. 층은 위에서부터 다시 쓸 수 있고, 바뀐 층부터는 새로 만듭니다. 자주 바뀌는 코드를 뒤에 둬야 설치 층을 다시 씁니다.
3. 안전하지 않습니다. 앞 층에 그대로 남아 있어 꺼낼 수 있습니다.
4. 받고 켜는 시간이 줄고, 저장 비용이 줄고, 들어 있는 프로그램이 적어 보안 구멍도 줄어듭니다.
5. `docker logs`로 앱 오류를, `docker inspect`의 Health 부분에서 검사 결과를 봅니다. 그다음 `docker exec`로 안에서 `/health`를 직접 불러 봅니다.

➡️ 다음: [11. Compose](../11-compose/study.md)
