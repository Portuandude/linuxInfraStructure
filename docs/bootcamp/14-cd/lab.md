# 14. CD: 실습과제

> **상황:** 배포 담당자가 퇴사했고 순서는 그 사람 머릿속에만 있었습니다. 누구나 명령 하나로 안전하게 배포하게 만드세요.
> **준비:** 12단계 구성이 켜져 있어야 합니다. (`docker compose up -d`)

## 과제 1. 버전을 밖에서 정하기

`compose.yml`의 앱 이미지를 `${IMAGE:-hello-ops}:${TAG:-0.1.0}`으로 바꾸고 `.env`에 `TAG=0.1.0`을 적으세요.
`build:` 부분은 지웁니다. 이제 서버는 이미지를 만들지 않고 받기만 합니다.

## 과제 2. 새 버전과 고장 난 버전 준비하기

| 태그 | 내용 |
|---|---|
| `hello-ops:0.2.0` | 정상. 버전만 0.2.0 |
| `hello-ops:0.3.0-broken` | `/health`가 500을 주는 고장 난 버전. 앱에 `BROKEN=1` 환경변수를 새기면 됨 |

## 과제 3. 배포 스크립트

`hello-ops/scripts/deploy.sh`를 만드세요. `bash scripts/deploy.sh 0.2.0`처럼 씁니다.

1. app1, app2, app3을 **한 대씩** 새 버전으로 바꾸고 건강해질 때까지 기다린다.
2. 성공하면 `.env`의 `TAG`를 새 버전으로 바꾸고 종료 코드 0.
3. 하나라도 건강하지 않으면 바꾼 앱을 **옛 버전으로 되돌리고** 종료 코드 1. `.env`의 `TAG`는 그대로.

## 과제 4. 증명하기

1. `loadcheck.sh`로 요청을 계속 보내면서 0.2.0을 배포한다. 실패가 몇 건인가?
2. 0.3.0-broken을 배포해 본다. 자동으로 되돌아오는가? 그동안 실패가 몇 건인가?
3. 두 결과를 `~/ops-lab/14/result.txt`에 적는다.

## 과제 5. 이미지 자동으로 올리기

`ci.yml`에 **publish** job을 추가하세요. `main`에 push됐을 때만, test와 image가 통과한 뒤
`ghcr.io/내아이디/hello-ops:커밋번호`로 올립니다. 끝나면 커밋합니다.

<details><summary>힌트</summary>

- 이 job에만 `packages: write` 권한을 줍니다.
- `ghcr.io` 주소는 **모두 소문자**여야 합니다. bash에서 `${GITHUB_REPOSITORY,,}`는 소문자로 바꿔 줍니다.
</details>

## 자동 채점

0.2.0이 배포된 상태에서 채점하세요. 채점기는 **여러분의 `deploy.sh`로 고장 난 버전을 실제로 배포해 보고** 되돌아오는지 봅니다. (1분쯤 걸림)

```text
bash ~/course/docs/bootcamp/check.sh 14
```

## 확인 문제

1. 서버에서 이미지를 다시 만들지 않고 CI에서 만든 것을 쓰는 이유는?
2. 롤링 배포 중에 두 버전이 섞입니다. 어떤 문제가 생길 수 있나요?
3. 헬스체크가 항상 200만 준다면 자동 롤백은 어떻게 되나요?
4. 새 버전이 DB의 칸 이름을 바꿉니다. 배포를 어떻게 나누겠습니까?
5. 금요일 저녁 배포를 피하는 팀이 많습니다. 왜일까요? 더 나은 답은?

---
---

# 정답

## 과제 1

```bash
cd ~/ops-lab/hello-ops
sed -i 's/^  image: hello-ops:0.1.0$/  image: ${IMAGE:-hello-ops}:${TAG:-0.1.0}/' compose.yml
sed -i '/^    build:$/,/^        APP_VERSION: "0.1.0"$/d' compose.yml
echo "TAG=0.1.0" >> .env
echo "TAG=0.1.0" >> .env.example
docker compose config | grep "image:"
docker compose up -d --wait
```

`sed` 대신 `nano`로 고쳐도 됩니다. `app1` 안의 `build:`부터 `APP_VERSION`까지 네 줄을 지우고 `image:` 한 줄을 바꾸는 일입니다.

## 과제 2

```bash
docker build --build-arg APP_VERSION=0.2.0 -t hello-ops:0.2.0 app
printf 'FROM hello-ops:0.2.0\nENV APP_VERSION=0.3.0-broken BROKEN=1\n' | docker build -t hello-ops:0.3.0-broken -
docker images hello-ops
```

`docker build -`는 Dockerfile을 파일 대신 파이프로 받습니다.

## 과제 3

```bash
cat > scripts/deploy.sh <<'EOF'
#!/usr/bin/env bash
# 한 대씩 새 버전으로 바꾸고, 건강하지 않으면 되돌린다.
# 사용법: deploy.sh 새버전태그
set -euo pipefail
cd "$(dirname "$0")/.."

new="${1:?사용법: deploy.sh 새버전태그}"
old="$(sed -n 's/^TAG=//p' .env)"
old="${old:-0.1.0}"
apps=(app1 app2 app3)
changed=()

switch() {  # switch 태그 앱
  TAG="$1" docker compose up -d --no-deps --no-build --wait --wait-timeout 40 "$2" &&
    docker compose exec -T lb nginx -s reload
}

echo "배포 시작: $old -> $new"
for app in "${apps[@]}"; do
  changed+=("$app")
  if switch "$new" "$app"; then
    echo "[$app] $new 정상"
    continue
  fi
  echo "[$app] $new 이(가) 건강하지 않습니다. $old(으)로 되돌립니다." >&2
  for back in "${changed[@]}"; do
    switch "$old" "$back"
  done
  echo "롤백 완료. 지금 버전은 $old 입니다." >&2
  exit 1
done

if grep -q '^TAG=' .env; then
  sed -i "s|^TAG=.*|TAG=$new|" .env
else
  echo "TAG=$new" >> .env
fi
echo "배포 완료: $new"
EOF
chmod +x scripts/deploy.sh
shellcheck scripts/deploy.sh
```

`TAG="$1" docker compose ...`처럼 명령 앞에 적은 값은 그 명령에만 쓰이고, `.env`보다 우선합니다.

> ⚠️ **`switch` 안의 `&&`를 빼면 안 됩니다.** `if`의 조건으로 부른 함수 안에서는 `set -e`가 꺼집니다.
> `&&` 없이 두 줄로 쓰면 첫 명령이 실패해도 다음 줄로 넘어가고, 마지막 명령이 성공했으니 "정상"으로 판단해
> **고장 난 버전을 끝까지 배포합니다.** 이 정답을 만들 때 실제로 겪은 버그이고, 고장 난 버전으로 시험해 봤기 때문에 찾았습니다.

## 과제 4

```bash
mkdir -p ~/ops-lab/14
echo "정상 배포(0.2.0) 중:" > ~/ops-lab/14/result.txt
(sleep 1; ./scripts/deploy.sh 0.2.0 > /tmp/deploy1.log 2>&1) &
(./scripts/loadcheck.sh 800 || true) >> ~/ops-lab/14/result.txt
wait
grep "배포 완료" /tmp/deploy1.log
echo "고장 난 버전(0.3.0-broken) 배포 중:" >> ~/ops-lab/14/result.txt
(sleep 1; ./scripts/deploy.sh 0.3.0-broken > /tmp/deploy2.log 2>&1) &
(./scripts/loadcheck.sh 800 || true) >> ~/ops-lab/14/result.txt
wait
grep -E "건강하지|롤백" /tmp/deploy2.log
cat ~/ops-lab/14/result.txt
curl -s http://localhost:8080/version
```

두 경우 모두 실패 0건이거나 아주 적어야 합니다. 요청이 배포보다 먼저 끝났다면 횟수를 늘려 다시 해 보세요.

> **한계를 알아 두세요.** 고장 난 버전은 `/health`만 고장이고 `/`는 답을 합니다. 그래서 손님은 실패를 겪지 않았습니다.
> 진짜로 모든 요청에 500을 주는 버전이었다면, 건강 확인을 기다리는 동안 요청의 약 1/3이 실패할 수 있습니다.
> 우리 Nginx 설정은 연결 실패만 다음 앱으로 넘기고 500 응답은 그대로 전달하기 때문입니다. 건강해진 **뒤에야** 손님을 보내는 방법은 17단계(readiness)에서 배웁니다.

## 과제 5

```bash
cat >> .github/workflows/ci.yml <<'EOF'

  publish:
    needs: [test, image]
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v7

      - name: 이미지 만들어 GHCR에 올리기
        env:
          TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          image="ghcr.io/${GITHUB_REPOSITORY,,}:${GITHUB_SHA}"
          echo "$TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
          docker build --build-arg APP_VERSION="$GITHUB_SHA" -t "$image" app
          docker push "$image"
EOF
git add compose.yml .env.example scripts .github
git commit -m "feat: 롤링 배포와 자동 롤백, GHCR 게시"
```

push하고 나면 GitHub 프로필의 **Packages**에서 이미지를 볼 수 있습니다. 올린 이미지로 배포하려면 이렇게 합니다.
처음 올린 이미지는 비공개일 수 있으니, 패키지 설정에서 공개로 바꾸거나 `docker login ghcr.io`를 먼저 하세요.

```text
echo "IMAGE=ghcr.io/내아이디/hello-ops" >> .env
docker pull ghcr.io/내아이디/hello-ops:커밋번호
bash scripts/deploy.sh 커밋번호
```

> `IMAGE`를 바꾸면 롤백할 옛 버전도 그 창고에서 찾습니다. 첫 전환 때는 옛 태그가 창고에 없어 롤백이 안 될 수 있습니다.
>
> 이 구성은 검사부터 이미지 게시까지 자동이고 서버 적용은 사람이 명령합니다(지속적 전달). 실제 회사에서는
> Actions가 SSH나 클라우드 API로 서버에 명령하거나, 서버 쪽 도구가 저장소를 보고 스스로 맞추는 방식(GitOps)을 씁니다.

## 확인 문제

1. 다시 만들면 그 사이 바탕 이미지나 라이브러리가 바뀌어 검사한 것과 다른 것이 나갈 수 있습니다.
2. 같은 손님이 옛 화면과 새 화면을 번갈아 볼 수 있고, 새 버전이 저장한 데이터를 옛 버전이 못 읽을 수 있습니다. 그래서 앞뒤 버전이 서로 이해하게 만들어야 합니다.
3. 고장을 알 수 없어 나쁜 버전이 끝까지 배포됩니다. 헬스체크는 실제로 일을 할 수 있는지를 확인해야 합니다.
4. ① 새 칸을 추가하고 두 칸에 모두 쓰는 앱을 배포 → ② 옛 데이터를 새 칸으로 옮김 → ③ 새 칸만 쓰는 앱 배포 → ④ 문제없으면 옛 칸 삭제.
5. 문제가 나도 대응할 사람이 적기 때문입니다. 더 나은 답은 자동 검사, 작은 변경, 자동 롤백으로 언제 배포해도 괜찮게 만드는 것입니다.

➡️ 다음: [15. 모니터링](../15-monitoring/study.md)
