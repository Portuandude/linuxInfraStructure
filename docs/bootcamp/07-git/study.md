# 07. Git과 GitHub

## 이번에 배울 것
- 변경 기록을 남기고 되돌리는 방법
- 브랜치와 병합, 충돌 해결
- GitHub에 올리고 Pull Request로 일하는 흐름

---

## 1. 왜 필요한가

`보고서_최종.docx`, `보고서_진짜최종.docx`를 만들어 본 적이 있을 것입니다. **Git**은 파일의 변화를 기록해
언제든 비교하고 되돌리게 해 주는 도구입니다. 데브옵스에서는 코드뿐 아니라 **서버 설정까지** Git에 넣습니다.
"누가 언제 왜 바꿨는지"가 남아 장애가 났을 때 가장 먼저 보는 자료가 됩니다.

- **Git**: 내 컴퓨터에서 기록하는 도구
- **GitHub**: Git 기록을 올려 함께 쓰는 웹사이트

## 2. 세 곳을 오간다

```text
작업 폴더  ── git add ──▶  대기실(스테이지)  ── git commit ──▶  저장소(기록)
 고친 파일                  이번에 기록할 것만                    사진처럼 남음
```

처음 한 번만 이름을 알려 줍니다. 여러분의 이름과 이메일로 바꾸세요.

```bash
git config --global user.name "Hong Gildong"
git config --global user.email "me@example.com"
git config --global init.defaultBranch main
```

```bash
mkdir -p ~/ops-lab/07/practice && cd ~/ops-lab/07/practice
git init                              # 이 폴더를 Git으로 관리 시작
echo "첫 줄" > note.txt
git status                            # 지금 상태. 헷갈리면 무조건 이것
git add note.txt                      # 대기실로
git commit -m "docs: 메모 추가"        # 기록
git log --oneline                     # 기록 목록
```

**커밋 메시지**는 미래의 나에게 쓰는 편지입니다. "수정"보다 "fix: 백업이 3개를 넘게 남던 문제 수정"이 좋습니다.
`feat`(기능), `fix`(고침), `docs`(문서), `ci`(자동화) 같은 말머리를 붙이는 팀이 많습니다.

## 3. 비교하고 되돌리기

```bash
echo "둘째 줄" >> note.txt
git diff                              # 아직 add 안 한 변화
git restore note.txt                  # 고친 것을 버리고 마지막 기록으로
cat note.txt
echo "잘못된 설정" >> note.txt
git commit -am "chore: 설정 변경"      # -a: 이미 관리 중인 파일을 add까지 함께
git revert --no-edit HEAD             # 그 커밋을 취소하는 새 커밋 만들기
git log --oneline
cat note.txt
```

> 이미 남과 공유한 기록은 지우지 말고 `revert`로 **취소 기록을 추가**합니다. 기록을 지우면 다른 사람의 저장소와 어긋납니다.

## 4. 브랜치와 병합

**브랜치**는 원본을 건드리지 않고 따로 작업하는 갈림길입니다.

```bash
git switch -c feature/title           # 새 브랜치를 만들어 이동
echo "제목: 운영 노트" > title.txt
git add title.txt
git commit -m "feat: 제목 추가"
git switch main                       # 돌아가면 title.txt가 안 보인다
ls
git merge --no-ff -m "merge: 제목 추가" feature/title    # 합치기 (합친 기록을 남김)
git log --oneline --graph
git branch -d feature/title           # 다 쓴 브랜치 지우기
```

## 5. 충돌

두 사람이 **같은 줄**을 다르게 고치면 Git이 결정하지 못하고 물어봅니다. 고장이 아니라 질문입니다.

```text
<<<<<<< HEAD
port=8080            ← 지금 브랜치의 내용
=======
port=9090            ← 합치려는 브랜치의 내용
>>>>>>> feature/port
```

해결 방법: ① 파일을 열어 표시 줄 세 개를 지우고 남길 내용만 둔다 → ② `git add 파일` → ③ `git commit`

## 6. 올리면 안 되는 것: .gitignore

비밀번호가 든 `.env`, 열쇠 파일, 로그, 내려받은 라이브러리는 올리지 않습니다. `.gitignore`에 이름을 적으면 Git이 무시합니다.

```bash
printf '.env\n*.log\n__pycache__/\n' > .gitignore
echo "PASSWORD=1234" > .env
git status --short                    # .env가 안 보인다
```

> ⚠️ 비밀번호를 한 번이라도 커밋해 올렸다면 파일을 지워도 기록에 남습니다. **비밀번호를 바꾸는 것**이 답입니다.

## 7. GitHub에 올리기

**HTTPS 비밀번호 대신 SSH 열쇠**를 씁니다. 5단계에서 본 열쇠 한 쌍입니다.

```text
ssh-keygen -t ed25519                 # 이미 있으면 덮어쓰지 말고 건너뛰기
cat ~/.ssh/id_ed25519.pub             # 이 한 줄을 복사 (.pub 인지 확인!)
```

1. GitHub → 오른쪽 위 프로필 → **Settings** → **SSH and GPG keys** → **New SSH key**에 붙여 넣습니다.
2. `ssh -T git@github.com`을 쳐서 내 아이디가 나오면 성공입니다.
3. GitHub에서 **New repository**로 빈 저장소를 만듭니다. (README 추가 체크는 끄기)
4. 연결하고 올립니다.

```text
git remote add origin git@github.com:내아이디/hello-ops.git
git push -u origin main
```

| 명령 | 뜻 |
|---|---|
| `git clone 주소` | 통째로 복사해 오기 |
| `git push` | 내 기록 올리기 |
| `git pull` | 남의 기록 받아 합치기 |

## 8. 팀이 일하는 흐름: Pull Request

```text
main에서 브랜치 만들기 → 고치고 커밋 → push → Pull Request 열기
→ 자동 검사(13단계) + 동료 리뷰 → main에 합치기
```

`main`에 바로 올리지 않는 이유는 `main`이 "언제나 배포할 수 있는 상태"여야 하기 때문입니다.
혼자 하는 프로젝트에서도 이 흐름을 지키면 포트폴리오에서 "일하는 방식"을 보여 줄 수 있습니다.

---

## 한 줄 요약
고치기 전에 브랜치, 의미 있을 때마다 커밋, 합치기 전에 Pull Request, 비밀은 절대 올리지 않기.

➡️ [실습과제](lab.md)
