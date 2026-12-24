# 02. 파일과 글자 다루기: 실습과제

> **상황:** "오전에 사이트가 가끔 오류가 났어요"라는 문의가 왔습니다. 로그에서 사실을 찾아 보고하세요.
> **준비:** study.md 1번대로 `~/ops-lab/02/access-log.txt`가 있어야 합니다.

## 과제 1. 숫자로 답하기

`~/ops-lab/02/answers.txt`를 만들어 아래 모양으로 답을 적으세요. `=` 양옆에 빈칸을 넣지 않습니다.

```text
total=전체 요청 수
errors=결과 코드가 500인 요청 수
top_ip=요청을 가장 많이 보낸 IP
error_path=500 오류가 난 주소(path)
not_found=결과 코드가 404인 요청 수
```

## 과제 2. 오류만 따로 모으기

500 오류가 난 줄만 모아 `~/ops-lab/02/errors.txt`로 저장하세요.

## 과제 3. 순위표 만들기

요청이 많은 IP **상위 3개**를 횟수와 함께 `~/ops-lab/02/top3.txt`에 저장하세요. 많은 순서입니다.

## 과제 4. 보고하기

팀장님께 보낼 보고를 `~/ops-lab/02/report.txt`에 3줄 이상 적으세요. **무엇이, 얼마나, 어디서** 일어났는지가 들어가야 합니다.
로그만으로 알 수 없는 것(원인)은 "아직 모름"이라고 적습니다.

## 자동 채점

```text
bash ~/course/docs/bootcamp/check.sh 2
```

## 확인 문제

1. `uniq -c` 앞에 `sort`를 쓰는 이유는?
2. 로그 파일이 10GB입니다. `cat`으로 열면 안 되는 이유와 대신 쓸 명령은?
3. `grep 500 access-log.txt | wc -l`로 500 오류 수를 세면 왜 틀릴 수 있나요?
4. `2>&1`은 무슨 뜻인가요?
5. 지금 막 들어오는 요청을 실시간으로 보려면?

---
---

# 정답

## 과제 1

```bash
cd ~/ops-lab/02
wc -l < access-log.txt
awk '$9 == 500' access-log.txt | wc -l
awk '{print $1}' access-log.txt | sort | uniq -c | sort -rn | head -n 1
awk '$9 == 500 {print $7}' access-log.txt | sort | uniq -c
awk '$9 == 404' access-log.txt | wc -l
cat > answers.txt <<'EOF'
total=200
errors=15
top_ip=203.0.113.7
error_path=/api/rooms
not_found=12
EOF
```

`cat > 파일 <<'EOF'`는 다음 `EOF`가 나올 때까지의 글을 파일에 넣는 방법입니다. `nano`로 적어도 똑같습니다.

## 과제 2

```bash
awk '$9 == 500' access-log.txt > errors.txt
```

## 과제 3

```bash
awk '{print $1}' access-log.txt | sort | uniq -c | sort -rn | head -n 3 > top3.txt
cat top3.txt
```

## 과제 4 (예시)

```bash
cat > report.txt <<'EOF'
[현상] 요청 200건 중 15건(7.5%)이 500 오류로 실패했습니다.
[범위] 오류는 모두 /api/rooms(회의실 예약) 주소에서만 났습니다. 다른 기능은 500 오류가 없습니다.
[원인] 아직 모릅니다. 접속 로그만으로는 알 수 없어 회의실 예약 앱의 로그를 확인하겠습니다.
EOF
```

좋은 보고는 **확인한 사실과 추측을 섞지 않습니다.**

## 확인 문제

1. `uniq`는 바로 옆에 붙어 있는 같은 줄만 묶습니다. 흩어져 있으면 따로 세므로 먼저 정렬해 모아야 합니다.
2. 10GB가 전부 화면으로 쏟아져 오래 걸리고 볼 수도 없습니다. `less`, `tail`, `grep`처럼 필요한 부분만 보는 명령을 씁니다.
3. 결과 코드가 아닌 곳에 500이 있어도 셉니다. 예를 들어 보낸 크기가 `5001`인 줄도 잡힙니다. `awk '$9 == 500'`처럼 칸을 지정해야 합니다.
4. 오류 출력(2번)을 정상 출력(1번)이 가는 곳으로 함께 보내라는 뜻입니다.
5. `tail -f 로그파일`. 특정 글자만 보려면 `tail -f 로그파일 | grep 500`.

➡️ 다음: [03. 사용자와 권한](../03-users-permissions/study.md)
