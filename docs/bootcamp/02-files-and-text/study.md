# 02. 파일과 글자 다루기

## 이번에 배울 것
- 큰 파일에서 필요한 부분만 보는 방법
- 명령을 이어 붙이는 파이프(`|`)
- 로그를 찾고, 자르고, 세는 방법

---

## 1. 왜 글자를 다루나

서버는 일어난 일을 **로그**라는 글자 파일에 적습니다. 리눅스에서는 설정도 글자 파일입니다.
그래서 "글자 파일에서 원하는 것을 빨리 찾는 능력"이 곧 "문제를 빨리 찾는 능력"이 됩니다.

연습용 로그를 준비합니다. 가상의 사내 서비스에 들어온 요청 200건입니다.

```bash
mkdir -p ~/ops-lab/02
cp ~/course/docs/bootcamp/starter/access-log.txt ~/ops-lab/02/
cd ~/ops-lab/02
```

한 줄은 이렇게 생겼습니다.

```text
203.0.113.7 - - [24/Dec/2026:09:00:21 +0900] "GET /login HTTP/1.1" 200 5120
└─ 누가 ──┘      └──────── 언제 ─────────┘   └─ 무엇을 ─┘        │    └ 보낸 크기
   $1                     $4 $5               $6 $7   $8        └ 결과 코드 $9
```

**결과 코드**는 요청이 어떻게 끝났는지를 나타냅니다. 지금은 이만큼만 기억하세요.
200은 성공, 404는 "그런 주소 없음", 500은 "서버 쪽 고장"입니다.

## 2. 파일 보기

| 명령 | 쓰임 |
|---|---|
| `cat 파일` | 전부 출력. 짧은 파일용 |
| `less 파일` | 한 화면씩. `/글자`로 검색, `q`로 나가기. 긴 파일용 |
| `head -n 5 파일` | 앞 5줄 |
| `tail -n 5 파일` | 뒤 5줄. 로그는 최신 내용이 뒤에 있으니 자주 씀 |
| `tail -f 파일` | 새로 쌓이는 내용을 계속 보여 줌. `Ctrl + C`로 멈춤 |
| `wc -l 파일` | 줄 수 세기 |

```bash
head -n 3 access-log.txt
wc -l access-log.txt
```

## 3. 찾기: grep과 find

`grep`은 **파일 안의 글자**를, `find`는 **파일 자체**를 찾습니다.

```bash
grep "/login" access-log.txt        # /login이 들어간 줄
grep -c "/login" access-log.txt     # 몇 줄인지만
grep -n "/login" access-log.txt     # 줄 번호와 함께
grep -v "/login" access-log.txt     # /login이 없는 줄
grep -i "GET" access-log.txt        # 대소문자 구분 없이
find ~/ops-lab -name "*.txt"        # 이름이 .txt로 끝나는 파일
```

## 4. 이어 붙이기: 파이프

`|`는 앞 명령의 결과를 뒤 명령에 넘깁니다. 공장의 컨베이어 벨트와 같습니다.

```bash
grep "/login" access-log.txt | head -n 3
```

작은 도구를 이어 큰 일을 하는 것, 이것이 리눅스 방식입니다.

## 5. 칸을 자르고 세기

`awk`는 한 줄을 빈칸으로 나눠 원하는 칸만 꺼냅니다. `$1`은 첫째 칸입니다.

```bash
awk '{print $1}' access-log.txt | head -n 3      # IP만
awk '$9 == 404 {print $7}' access-log.txt        # 결과가 404인 줄의 주소만
```

> `awk`의 `$9 == 404`처럼 **칸을 지정**하는 것이 `grep 404`보다 정확합니다.
> `grep 404`는 보낸 크기가 `4041`인 줄까지 잡습니다.

"무엇이 몇 번 나왔나"는 아래 조합으로 셉니다. 현업에서도 매일 쓰는 모양이니 외워 두세요.

```bash
awk '{print $9}' access-log.txt | sort | uniq -c | sort -rn
```

| 조각 | 하는 일 |
|---|---|
| `awk '{print $9}'` | 결과 코드만 꺼낸다 |
| `sort` | 같은 것끼리 붙여 놓는다 |
| `uniq -c` | **붙어 있는** 같은 줄을 묶어 센다. 그래서 `sort`가 먼저 와야 한다 |
| `sort -rn` | 숫자가 큰 순서로 |

## 6. 출력의 두 갈래

명령의 결과에는 **정상 출력**(1번)과 **오류 출력**(2번)이 따로 있습니다.

```bash
ls /etc/hosts /none > ok.txt 2> err.txt     # 정상은 ok.txt, 오류는 err.txt
cat ok.txt
cat err.txt
ls /etc/hosts /none > all.txt 2>&1          # 둘 다 all.txt에
ls /none 2> /dev/null                       # 오류는 버리기 (/dev/null은 블랙홀)
```

## 7. 파일 고치기: nano와 vim

```bash
nano memo.txt
```

`nano`는 화면 아래에 도움말이 있습니다. `Ctrl+O` 후 Enter로 저장, `Ctrl+X`로 나갑니다. 이 과정에서는 `nano`를 쓰면 됩니다.

다른 서버에 갔더니 `vi`(또는 `vim`)만 있을 수 있으니 이것만은 알아 두세요.

| 키 | 뜻 |
|---|---|
| `i` | 글자 입력 시작 |
| `Esc` | 입력 끝 |
| `:wq` + Enter | 저장하고 나가기 |
| `:q!` + Enter | 저장하지 않고 나가기 |

> 💡 설정 파일을 고치기 전에는 항상 사본을 만듭니다: `cp app.conf app.conf.bak`

---

## 한 줄 요약
로그 분석은 "찾고(grep) → 자르고(awk) → 세는(sort | uniq -c)" 일을 파이프로 잇는 것이다.

➡️ [실습과제](lab.md)
