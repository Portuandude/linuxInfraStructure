# 06. 셸 스크립트와 예약 실행

## 이번에 배울 것
- 치던 명령을 파일로 묶어 자동화하는 방법
- 실수해도 안전하게 멈추는 스크립트 쓰기
- `cron`으로 정해진 시간에 실행하기

---

## 1. 첫 스크립트

매일 같은 명령 다섯 개를 친다면 파일에 적어 두고 한 번에 실행하면 됩니다. 그 파일이 **셸 스크립트**입니다.

```bash
mkdir -p ~/ops-lab/06 && cd ~/ops-lab/06
cat > hello.sh <<'EOF'
#!/usr/bin/env bash
echo "안녕하세요, $(whoami)님"
echo "지금은 $(date '+%H:%M') 입니다"
EOF
chmod +x hello.sh
./hello.sh
```

첫 줄 `#!/usr/bin/env bash`는 "이 파일은 bash로 실행하라"는 표시입니다.

## 2. 변수와 인자

```bash
cat > greet.sh <<'EOF'
#!/usr/bin/env bash
name="$1"                     # 첫 번째 인자
count="${2:-1}"               # 두 번째 인자. 없으면 1
echo "$name 님, $count 번째 방문"
echo "받은 인자는 모두 $# 개"
EOF
bash greet.sh minsu 3
bash greet.sh minsu
```

- `=` 양옆에 **빈칸을 넣지 않습니다.** `name = "a"`는 오류입니다.
- 변수는 **큰따옴표**로 감쌉니다. `rm $file`에서 파일 이름이 `my file`이면 `my`와 `file` 두 개를 지우려 합니다. `rm "$file"`이 맞습니다.

## 3. 조건과 반복

```bash
cat > check-disk.sh <<'EOF'
#!/usr/bin/env bash
limit="${1:-80}"
used=$(df --output=pcent / | tail -n 1 | tr -dc '0-9')

if [ "$used" -ge "$limit" ]; then
  echo "경고: 디스크 ${used}% 사용 (기준 ${limit}%)"
  exit 1
fi
echo "정상: 디스크 ${used}% 사용"
EOF
bash check-disk.sh 99
bash check-disk.sh 0 || echo "종료 코드가 0이 아니다 = 실패"
```

| 조건 | 뜻 |
|---|---|
| `[ -f 파일 ]` / `[ -d 폴더 ]` | 파일 / 폴더가 있다 |
| `[ -z "$a" ]` | 글자가 비었다 |
| `[ "$a" = "$b" ]` | 글자가 같다 |
| `[ "$n" -ge 80 ]` | 숫자가 80 이상 (`-gt` 초과, `-le` 이하, `-lt` 미만, `-eq` 같음) |

```bash
for port in 8100 8101 8199; do
  if curl -s -o /dev/null -m 2 "http://localhost:$port"; then
    echo "$port 열림"
  else
    echo "$port 닫힘"
  fi
done
```

## 4. 종료 코드: 기계끼리의 신호

모든 명령은 끝날 때 숫자를 남깁니다. **0은 성공, 나머지는 실패**입니다. 사람 눈에는 안 보이지만
systemd, cron, 13단계의 CI가 모두 이 숫자로 성공과 실패를 판단합니다.

```bash
ls /etc/hosts > /dev/null; echo $?       # 0
ls /none 2> /dev/null; echo $?           # 0이 아님
```

그래서 스크립트도 실패하면 `exit 1`로 끝내야 합니다. 오류 글은 `>&2`로 오류 출력에 보냅니다.

## 5. 안전장치 한 줄

```text
set -euo pipefail
```

| 옵션 | 없으면 생기는 일 |
|---|---|
| `-e` | 중간에 실패해도 다음 줄로 계속 간다 |
| `-u` | 변수 이름을 틀려도 빈칸으로 처리한다. `rm -rf "$DRI/"`가 `rm -rf "/"`가 되는 사고가 이렇게 난다 |
| `-o pipefail` | 파이프 앞 명령이 실패해도 마지막만 성공하면 성공으로 친다 |

운영에 쓰는 스크립트에는 항상 둘째 줄에 넣습니다. 그리고 `shellcheck`가 흔한 실수를 찾아 줍니다.

```bash
sudo apt install -y shellcheck
shellcheck check-disk.sh && echo "문제 없음"
```

## 6. 압축과 백업

```bash
mkdir -p src && echo "중요한 데이터" > src/data.txt
tar -czf backup.tar.gz src        # 묶고 압축 (c: 만들기, z: 압축, f: 파일 이름)
tar -tzf backup.tar.gz            # 안에 뭐가 있나 (t)
mkdir -p restore
tar -xzf backup.tar.gz -C restore # 풀기 (x). -C: 여기에
cat restore/src/data.txt
```

> **복구해 보지 않은 백업은 백업이 아닙니다.** 현업에서 백업 파일이 비어 있던 것을 사고 당일에 알게 되는 일이 실제로 있습니다.

## 7. 예약 실행: cron

```text
┌ 분 (0-59)
│ ┌ 시 (0-23)
│ │ ┌ 일 (1-31)
│ │ │ ┌ 월 (1-12)
│ │ │ │ ┌ 요일 (0-7, 0과 7은 일요일)
│ │ │ │ │
30 2 * * *   /home/student/backup.sh       매일 새벽 2시 30분
*/10 * * * * /home/student/check.sh        10분마다
0 9 * * 1    /home/student/report.sh       매주 월요일 9시
```

`crontab -e`로 고치고 `crontab -l`로 봅니다. 사람들이 자주 걸리는 세 가지입니다.

1. **경로**: cron은 내 터미널과 환경이 달라 명령이나 파일을 못 찾기도 합니다. 전체 경로로 적습니다.
2. **조용한 실패**: 화면이 없으니 결과를 파일로 남깁니다. `>> /경로/backup.log 2>&1`
3. **꺼진 컴퓨터**: 그 시간에 PC나 WSL이 꺼져 있으면 실행되지 않습니다. 놓친 일을 나중에 하지도 않습니다.

---

## 한 줄 요약
좋은 스크립트는 `set -euo pipefail`로 시작하고, 실패하면 실패했다고(종료 코드) 말한다.

➡️ [실습과제](lab.md)
