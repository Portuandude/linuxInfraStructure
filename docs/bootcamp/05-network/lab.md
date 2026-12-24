# 05. 네트워크: 실습과제

> **상황:** "공지 페이지가 안 열려요"라는 문의가 하루에 세 건 왔습니다. 증상은 같아 보이지만 원인은 모두 다릅니다.
> **준비:** 4단계의 `notice` 서비스(8100번 포트)가 켜져 있어야 합니다.

## 과제 1. 우리 서버 신분증

`~/ops-lab/05/network.txt`에 적으세요.

```text
gateway=내 게이트웨이 IP
notice_process=8100번 포트를 듣고 있는 프로그램 이름
hosts_24=/24 네트워크에서 기기에 줄 수 있는 IP 개수
hosts_26=/26 네트워크에서 기기에 줄 수 있는 IP 개수
```

## 과제 2. 문의 세 건 진단하기

아래 세 줄을 하나씩 쳐서 증상을 보고, `~/ops-lab/05/diagnosis.txt`에 원인을 고르세요.
고를 말: `dns`, `port`, `path`

```text
curl http://notice.company.invalid:8100/
curl http://localhost:8199/
curl -I http://localhost:8100/notic.html
```

```text
case1=
case2=
case3=
```

## 과제 3. 이름 붙이기

`http://notice.lab:8100`으로 공지 페이지가 열리게 하세요. DNS 서버는 만들지 않습니다.

## 과제 4. 나만 쓰는 서비스

`python3 -m http.server`에는 듣는 주소를 정하는 `--bind` 옵션이 있습니다.
**이 컴퓨터 안에서만** 접속되는 8102번 서버를 잠깐 켜고, `ss` 결과 중 그 줄을 `~/ops-lab/05/local-only.txt`에 저장한 뒤 끄세요.

## 자동 채점

```text
bash ~/course/docs/bootcamp/check.sh 5
```

## 확인 문제

1. 주소창에 `http://example.com`을 치고 화면이 뜰 때까지의 과정을 설명해 보세요. (면접 단골)
2. `Connection refused`와 `Connection timed out`은 어떻게 다른가요?
3. 서버 안에서 `curl localhost:3000`은 되는데 다른 PC에서 안 됩니다. 의심할 것 두 가지는?
4. 404와 502를 봤을 때 각각 어디부터 보겠습니까?
5. SSH 개인키를 실수로 GitHub에 올렸습니다. 파일만 지우면 될까요?

---
---

# 정답

## 과제 1

```bash
mkdir -p ~/ops-lab/05
ip route
sudo ss -tlnp | grep 8100
cat > ~/ops-lab/05/network.txt <<EOF
gateway=$(ip route | awk '/^default/ {print $3; exit}')
notice_process=python3
hosts_24=254
hosts_26=62
EOF
cat ~/ops-lab/05/network.txt
```

/26은 남은 비트가 32-26=6개라 2의 6제곱인 64개, 여기서 2개를 빼 62개입니다.

## 과제 2

- 1번: `Could not resolve host`. 이름을 못 찾았으니 **DNS** 문제입니다.
- 2번: `Connection refused`(또는 `Failed to connect`). 컴퓨터까지는 갔지만 8199번 **포트**에 아무도 없습니다.
- 3번: `404`. 서버는 살아서 대답했고 **주소(path)** 가 틀렸습니다.

```bash
cat > ~/ops-lab/05/diagnosis.txt <<'EOF'
case1=dns
case2=port
case3=path
EOF
```

## 과제 3

`/etc/hosts`는 DNS보다 먼저 봅니다.

```bash
echo "127.0.0.1 notice.lab" | sudo tee -a /etc/hosts
curl http://notice.lab:8100
```

`tee -a`의 `-a`를 빼면 `/etc/hosts` 내용이 모두 사라지니 조심하세요.

> WSL은 Ubuntu를 다시 열 때 `/etc/hosts`를 새로 만들 수 있습니다. 줄이 사라졌다면 다시 추가하고 채점하면 됩니다.

## 과제 4

```bash
python3 -m http.server 8102 --bind 127.0.0.1 >/dev/null 2>&1 &
sleep 1
ss -tln | grep 8102 > ~/ops-lab/05/local-only.txt
cat ~/ops-lab/05/local-only.txt
pkill -f "http.server 8102"
```

`127.0.0.1:8102`로 보이면 맞습니다. `0.0.0.0:8102`면 밖에도 열린 것입니다.

## 확인 문제

1. ① DNS로 `example.com`의 IP를 찾고 ② 그 IP까지 길을 찾아가 ③ 80번 포트로 TCP 연결을 맺고 ④ HTTP로 페이지를 요청해 ⑤ 받은 HTML을 브라우저가 그립니다. HTTPS라면 ③과 ④ 사이에 인증서를 확인하고 암호화를 준비하는 과정이 들어갑니다.
2. refused는 상대가 바로 거절한 것이라 컴퓨터는 살아 있고 그 포트에 서비스가 없는 경우가 많습니다. timed out은 대답이 없는 것이라 방화벽이 조용히 버리거나 길이 끊긴 경우가 많습니다.
3. 서비스가 `127.0.0.1`로만 듣고 있는지(`ss -tlnp`), 방화벽이 3000번을 막는지입니다.
4. 404는 요청 주소와 파일 위치·경로 설정, 502는 뒤에 있는 앱이 살아 있는지와 앱 로그부터 봅니다.
5. 안 됩니다. Git에는 과거 기록이 남고 이미 누군가 복사했을 수 있습니다. **그 열쇠를 서버에서 즉시 빼고 새 열쇠로 바꿔야** 합니다.

➡️ 다음: [06. 셸 스크립트](../06-shell-script/study.md)
