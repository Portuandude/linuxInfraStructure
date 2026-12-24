# 13. CI: 실습과제

> **상황:** 지난주에 누군가 테스트를 안 돌리고 합쳐서 서비스가 깨졌습니다. 다시는 그럴 수 없게 만드세요.

## 과제 1. 워크플로 만들기

`hello-ops/.github/workflows/ci.yml`을 만드세요.

- PR과 `main` push 때 실행한다. 권한은 `contents: read`만.
- **test** job: 단위 테스트, `shellcheck scripts/*.sh`, `docker compose config -q`
- **image** job: test가 통과한 뒤에 실행. 이미지를 만들고, 컨테이너를 켜고, `/health`가 200인지 확인한다.

<details><summary>힌트</summary>

- CI에는 `.env`가 없습니다. Compose 검사 때 `DB_PASSWORD`를 임시 값으로 주어야 합니다.
- 켜자마자 부르면 실패할 수 있습니다. `curl --retry 10 --retry-delay 1 --retry-all-errors`를 써 보세요.
</details>

## 과제 2. 내 PC에서 먼저 돌려 보기

워크플로에 적은 명령들을 내 PC에서 차례로 쳐서 모두 성공하는지 확인하세요.

## 과제 3. PR로 올리기

`ci/add-workflow` 브랜치로 push하고 PR을 열어 초록불을 확인한 뒤 합치세요.

## 과제 4. 빨간불 만들기

1. `break/health` 브랜치에서 `app.py`의 `/health`가 200 대신 201을 주도록 바꿔 PR을 연다.
2. 어느 step이 왜 실패했는지 읽고 `~/ops-lab/13/red.txt`에 적는다. (실패한 테스트 이름이 들어가야 함)
3. 되돌리고 PR을 닫는다. 합치지 않는다!

GitHub 없이 하려면 내 PC에서 테스트를 돌려 같은 실패를 봐도 됩니다.

## 과제 5. 문 잠그기

study.md 6번대로 검사를 통과해야만 `main`에 합쳐지게 설정하세요. (자동 채점 안 됨)

## 자동 채점

```text
bash ~/course/docs/bootcamp/check.sh 13
```

GitHub의 초록불은 채점기가 볼 수 없으니 직접 확인하세요.

## 확인 문제

1. CI가 없는 팀에서 생기는 문제 두 가지는?
2. 내 PC에서는 통과하는데 CI에서만 실패합니다. 의심할 것은?
3. `needs: test`를 적는 이유는?
4. 테스트가 가끔만 실패합니다(플레이키). 다시 돌려 통과시키면 될까요?
5. `permissions: contents: read`를 왜 적나요?

---
---

# 정답

## 과제 1

```bash
cd ~/ops-lab/hello-ops
git switch -c ci/add-workflow
mkdir -p .github/workflows
cat > .github/workflows/ci.yml <<'EOF'
name: ci

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7

      - name: 단위 테스트
        working-directory: app
        run: python3 -m unittest -v

      - name: 스크립트 검사
        run: shellcheck scripts/*.sh

      - name: Compose 파일 검사
        env:
          DB_PASSWORD: ci-only
        run: docker compose config -q

  image:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7

      - name: 이미지 만들기
        run: docker build --build-arg APP_VERSION=ci -t hello-ops:ci app

      - name: 스모크 테스트
        run: |
          docker run -d --name smoke -p 8000:8000 hello-ops:ci
          curl -f --retry 10 --retry-delay 1 --retry-all-errors http://localhost:8000/health

      - name: 실패하면 앱 로그 보기
        if: failure()
        run: docker logs smoke
EOF
```

DB 없이 켜면 앱은 방문 수를 메모리에 셉니다. 그래서 스모크 테스트에는 DB가 필요 없습니다.

## 과제 2

```bash
(cd app && python3 -m unittest -v)
shellcheck scripts/*.sh
DB_PASSWORD=ci-only docker compose config -q
docker build --build-arg APP_VERSION=ci -t hello-ops:ci app
docker run -d --name smoke -p 8000:8000 hello-ops:ci
curl -f --retry 10 --retry-delay 1 --retry-all-errors http://localhost:8000/health
docker rm -f smoke
docker rmi hello-ops:ci
```

## 과제 3

```bash
git add .github
git commit -m "ci: PR마다 테스트와 이미지 빌드"
```

```text
git push -u origin ci/add-workflow
```

GitHub에서 **Compare & pull request**를 눌러 PR을 열고, 초록불이 되면 합칩니다. 그다음 내 PC를 맞춥니다.

```text
git switch main
git pull
```

GitHub 없이 진행 중이라면 내 PC에서 합칩니다.

```bash
git switch main
git merge --no-ff -m "merge: CI 추가" ci/add-workflow
```

## 과제 4

```bash
git switch -c break/health
sed -i 's/return 200, {"status": "ok"}/return 201, {"status": "ok"}/' app/app.py
(cd app && python3 -B -m unittest 2>&1 | grep -E "^(FAIL|AssertionError|Ran|FAILED)") || true
git restore app/app.py
git switch main
git branch -d break/health
mkdir -p ~/ops-lab/13
echo "단위 테스트 step의 test_health_ok가 실패. 200이어야 하는데 201이 왔다." > ~/ops-lab/13/red.txt
```

`-B`는 파이썬이 실행용 사본(`__pycache__`)을 남기지 않게 합니다. 고치고 되돌리기를 1초 안에 하면 옛 사본이 쓰여 헷갈릴 수 있어서 넣었습니다.

## 확인 문제

1. 검사를 사람 기억에 맡겨 빠뜨리게 되고, 여러 사람의 변경이 합쳐진 뒤에야 문제가 드러나 누구의 어떤 변경 때문인지 찾기 어렵습니다.
2. 내 PC에만 있는 것(설치된 프로그램, `.env`, 커밋하지 않은 파일)과 버전 차이입니다. `git status`로 빠뜨린 파일부터 봅니다.
3. 테스트가 실패했는데 이미지를 만드는 것은 낭비이고, 뒤에 배포가 붙으면 위험하기 때문입니다.
4. 당장은 넘어가도 신뢰가 무너집니다. 모두가 빨간불을 "또 그거겠지" 하고 무시하게 됩니다. 원인(시간, 순서, 외부 서비스에 기대는 부분)을 찾아 고쳐야 합니다.
5. 워크플로나 외부 부품이 나쁜 코드에 감염돼도 저장소를 고칠 수 없게 피해를 줄이기 위해서입니다. 최소 권한 원칙입니다.

➡️ 다음: [14. CD](../14-cd/study.md)
