# 06. 셸 스크립트: 실습과제

> **상황:** 지난주에 동료가 파일을 지웠는데 백업이 없었습니다. 매일 자동으로 도는 백업을 만드세요.

## 과제 1. 백업 스크립트

`~/ops-lab/06/backup.sh`를 만드세요. 이렇게 실행합니다.

```text
bash backup.sh 원본폴더 저장폴더
```

조건은 다음과 같습니다.

1. 저장 폴더에 `backup-날짜-시각.tar.gz` 파일을 만든다. (예: `backup-20261224-023000.tar.gz`)
2. 저장 폴더가 없으면 만든다.
3. 원본 폴더가 없으면 오류 글을 내고 **종료 코드 1**로 끝난다.
4. 백업은 **최근 3개만** 남기고 오래된 것은 지운다.
5. `set -euo pipefail`을 쓴다.

<details><summary>힌트</summary>

- 날짜 이름: `$(date +%Y%m%d-%H%M%S)`
- 최신순 목록: `ls -1t 폴더/backup-*.tar.gz`. 이 중 4번째부터: `tail -n +4`
- 목록을 받아 지우기: `| xargs -r rm --`
- 빨리 여러 번 돌려 시험할 때는 사이에 `sleep 1`을 넣으세요. 이름이 초 단위라서 겹칩니다.
</details>

## 과제 2. 복구 연습

`~/ops-lab/02`를 백업해 `~/ops-lab/06/backups`에 저장하고, 그 백업을 `~/ops-lab/06/restored`에 푸세요.
원본의 `answers.txt`와 복구한 `answers.txt`가 같은지 `cmp`나 `diff`로 확인합니다.

## 과제 3. 예약하기

`~/ops-lab/02`를 **매일 새벽 2시 30분**에 백업하도록 cron에 등록하세요. 결과는 `~/ops-lab/06/backup.log`에 남깁니다.

## 과제 4. 시험하기

일부러 없는 폴더를 넣어 실행하고 `echo $?`가 1인지, 4번 넘게 실행해도 파일이 3개만 남는지 확인하세요.

## 자동 채점

채점기는 임시 폴더에서 여러분의 `backup.sh`를 실제로 실행해 봅니다. (약 5초)

```text
bash ~/course/docs/bootcamp/check.sh 6
```

## 확인 문제

1. 종료 코드는 누가 왜 쓰나요?
2. 변수를 큰따옴표로 감싸야 하는 이유는?
3. `set -u`가 막아 주는 사고를 예로 들어 보세요.
4. 손으로 돌리면 되는데 cron에서는 안 됩니다. 의심할 것은?
5. 백업을 원본과 같은 디스크에만 두면 무엇이 문제인가요?

---
---

# 정답

## 과제 1

```bash
mkdir -p ~/ops-lab/06
cat > ~/ops-lab/06/backup.sh <<'EOF'
#!/usr/bin/env bash
# 사용법: backup.sh 원본폴더 저장폴더
set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "사용법: $0 원본폴더 저장폴더" >&2
  exit 1
fi

src="$1"
dest="$2"
keep=3

if [ ! -d "$src" ]; then
  echo "오류: 원본 폴더가 없습니다: $src" >&2
  exit 1
fi

mkdir -p "$dest"
file="$dest/backup-$(date +%Y%m%d-%H%M%S).tar.gz"
tar -czf "$file" -C "$(dirname "$src")" "$(basename "$src")"

# 최신순으로 줄 세워 keep개를 넘는 것만 지운다
ls -1t "$dest"/backup-*.tar.gz | tail -n +$((keep + 1)) | xargs -r rm --

echo "$(date '+%F %T') 백업 완료: $file"
EOF
chmod +x ~/ops-lab/06/backup.sh
```

`-C 폴더`는 "그 폴더로 가서 묶어라"는 뜻입니다. 이렇게 하면 백업 안에 긴 전체 경로가 들어가지 않아 풀기 편합니다.
`shellcheck`가 `ls` 결과를 쓰지 말라고 알려 줄 수 있습니다. 파일 이름에 특이한 글자가 있을 때의 경고인데, 여기서는 이름을 우리가 정하므로 괜찮습니다.

## 과제 2

```bash
cd ~/ops-lab/06
./backup.sh ~/ops-lab/02 ~/ops-lab/06/backups
mkdir -p restored
tar -xzf "$(ls -1t backups/backup-*.tar.gz | head -n 1)" -C restored
cmp ~/ops-lab/02/answers.txt restored/02/answers.txt && echo "복구 성공"
```

## 과제 3

`crontab -e`를 열어 아래 줄을 넣습니다. `student`는 내 사용자 이름으로 바꾸세요.

```text
30 2 * * * /home/student/ops-lab/06/backup.sh /home/student/ops-lab/02 /home/student/ops-lab/06/backups >> /home/student/ops-lab/06/backup.log 2>&1
```

편집기를 열지 않고 명령으로 추가할 수도 있습니다. 기존 목록을 꺼내 한 줄을 더해 다시 넣는 방식입니다.

```bash
line="30 2 * * * $HOME/ops-lab/06/backup.sh $HOME/ops-lab/02 $HOME/ops-lab/06/backups >> $HOME/ops-lab/06/backup.log 2>&1"
(crontab -l 2>/dev/null || true; echo "$line") | crontab -
crontab -l
```

## 과제 4

```bash
~/ops-lab/06/backup.sh /none /tmp/x || echo "종료 코드: $?"
for i in 1 2 3 4 5; do ~/ops-lab/06/backup.sh ~/ops-lab/02 ~/ops-lab/06/backups; sleep 1; done
ls ~/ops-lab/06/backups
```

## 확인 문제

1. systemd, cron, CI, 다른 스크립트 같은 프로그램이 성공과 실패를 판단할 때 씁니다. 사람처럼 글을 읽지 못하기 때문입니다.
2. 값에 빈칸이 있으면 여러 개로 쪼개집니다. 엉뚱한 파일을 지우거나 오류가 납니다.
3. `rm -rf "$BACKUP_DIR/"`에서 변수 이름을 틀리면 `rm -rf "/"`가 됩니다. `-u`가 있으면 없는 변수를 쓰는 순간 멈춥니다.
4. 경로(전체 경로인지), 실행 권한, 환경변수 차이, 그 시간에 컴퓨터가 켜져 있었는지, 로그 파일의 오류 글입니다.
5. 디스크가 고장 나면 원본과 백업이 함께 사라집니다. 흔히 말하는 3-2-1 규칙은 사본 3개, 저장 매체 2종류, 그중 1개는 다른 장소입니다.

➡️ 다음: [07. Git과 GitHub](../07-git/study.md)
