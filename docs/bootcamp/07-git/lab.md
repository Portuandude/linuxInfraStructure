# 07. Git: 실습과제

> **상황:** 이제부터 졸업 때까지 키울 서비스 `hello-ops`의 저장소를 만듭니다. **이 폴더는 지우지 마세요.**
> 뒤 단계가 모두 이 저장소 위에서 이어집니다.

## 과제 1. 저장소 시작하기

`~/ops-lab/hello-ops`에 Git 저장소를 만드세요. (기본 브랜치 이름은 `main`)

1. 수업 자료의 `starter/app` 폴더를 통째로 `hello-ops/app`으로 복사한다.
2. `README.md`에 서비스 이름과 한 줄 소개를 적는다.
3. `.gitignore`에 `.env`, `*.log`, `__pycache__/`를 적는다.
4. `.env` 파일을 만들어 `DB_PASSWORD=아무값`을 적는다. 이 파일은 **커밋되면 안 된다.**
5. 첫 커밋을 한다.

## 과제 2. 브랜치로 일하기

`feature/runbook` 브랜치에서 `docs/runbook.md`를 만들어 "서비스가 안 될 때 확인 순서"를 3줄 이상 적고,
커밋한 뒤 `main`에 **합친 기록이 남게**(`--no-ff`) 합치세요.

> **런북(runbook)** 은 장애 때 보고 따라 하는 순서표입니다. 뒤 단계에서 계속 채워 갑니다.

## 과제 3. 충돌 해결하기

1. `main`의 `README.md`에 `port: 8000`이라는 줄을 넣고 커밋한다.
2. 새 브랜치 `feature/port`에서 그 줄을 `port: 9000`으로 바꿔 커밋한다.
3. `main`으로 돌아와 그 줄을 `port: 8080`으로 바꿔 커밋한다.
4. `feature/port`를 합친다. 충돌이 나면 **`port: 8080`으로 결정**하고 마무리한다.

## 과제 4. GitHub에 올리기

study.md 7번대로 GitHub에 `hello-ops` 저장소를 만들어 올리세요. 13단계에서 필요합니다.
올린 뒤 웹에서 `.env`가 **보이지 않는지** 꼭 확인하세요. (채점에서는 연결 여부만 봅니다)

## 자동 채점

```text
bash ~/course/docs/bootcamp/check.sh 7
```

## 확인 문제

1. `add`와 `commit`을 나눠 놓은 이유는?
2. 이미 push한 커밋이 잘못됐습니다. 어떻게 되돌리나요?
3. `.gitignore`에 `.env`를 적었는데 계속 추적됩니다. 왜일까요?
4. 서버 설정 파일을 Git으로 관리하면 좋은 점은?
5. `git fetch`와 `git pull`은 어떻게 다를까요? (찾아보기)

---
---

# 정답

## 과제 1

```bash
mkdir -p ~/ops-lab/hello-ops && cd ~/ops-lab/hello-ops
git init -b main
cp -r ~/course/docs/bootcamp/starter/app app
cat > README.md <<'EOF'
# hello-ops
방문 수를 세는 작은 웹 서비스입니다. 인프라와 데브옵스를 배우며 키워 갑니다.
EOF
printf '.env\n*.log\n__pycache__/\n' > .gitignore
echo "DB_PASSWORD=change-me-please" > .env
git add .
git status --short
git commit -m "feat: hello-ops 앱과 README 추가"
```

`git status --short`에 `.env`가 없는지 보는 것이 핵심입니다.

## 과제 2

```bash
git switch -c feature/runbook
mkdir -p docs
cat > docs/runbook.md <<'EOF'
# hello-ops 런북
1. `curl http://서버:포트/health`가 200인지 본다.
2. 프로세스가 켜져 있는지 본다.
3. 로그의 마지막 오류 문장을 읽는다.
EOF
git add docs
git commit -m "docs: 장애 확인 순서 런북 추가"
git switch main
git merge --no-ff -m "merge: 런북 추가" feature/runbook
git branch -d feature/runbook
```

## 과제 3

```bash
echo "port: 8000" >> README.md
git commit -am "docs: 포트 적기"
git switch -c feature/port
sed -i 's/port: 8000/port: 9000/' README.md
git commit -am "docs: 포트를 9000으로"
git switch main
sed -i 's/port: 8000/port: 8080/' README.md
git commit -am "docs: 포트를 8080으로"
git merge feature/port || true
cat README.md
```

`sed -i 's/가/나/' 파일`은 파일 안의 "가"를 "나"로 바꿉니다. `nano`로 고쳐도 됩니다.
충돌 표시가 보이면 표시 줄 세 개와 `port: 9000`을 지우고 `port: 8080`만 남깁니다. 아래는 그 작업을 명령으로 한 것입니다.

```bash
sed -i -e '/^<<<<<<< /d' -e '/^=======$/d' -e '/^>>>>>>> /d' -e '/^port: 9000$/d' README.md
cat README.md
git add README.md
git commit -m "merge: 포트는 8080으로 결정"
git log --oneline --graph
```

## 과제 4

```text
git remote add origin git@github.com:내아이디/hello-ops.git
git push -u origin main
```

`Permission denied (publickey)`가 나오면 공개키가 GitHub에 등록되지 않은 것입니다. `ssh -T git@github.com`으로 확인하세요.

## 확인 문제

1. 한꺼번에 고친 것 중 이번에 기록할 것만 골라 의미 있는 단위로 나누기 위해서입니다.
2. `git revert 커밋번호`로 취소하는 커밋을 새로 만들어 push합니다. 공유한 기록은 지우지 않습니다.
3. 이미 커밋된 파일은 `.gitignore`가 막지 못합니다. `git rm --cached .env`로 관리 대상에서 빼고 커밋하고, 비밀번호는 바꿔야 합니다.
4. 누가 언제 왜 바꿨는지 남고, 잘못되면 되돌릴 수 있고, 새 서버에 똑같이 적용할 수 있고, 적용 전에 리뷰할 수 있습니다.
5. `fetch`는 원격의 새 기록을 받아만 오고, `pull`은 받아서 내 브랜치에 합치기까지 합니다.

➡️ 다음: [08. 웹 서버](../08-web-server/study.md)
