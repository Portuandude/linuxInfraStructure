# 04. 프로세스와 서비스: 실습과제

> **상황:** 사내 공지 페이지를 24시간 켜 두어야 합니다. 새벽에 죽어도 사람이 깨지 않고 저절로 살아나야 합니다.

## 과제 1. 공지 서비스 만들기

`notice`라는 이름의 systemd 서비스를 만드세요.

- `/opt/notice/index.html`에 `notice ok`라는 글을 넣는다.
- `python3 -m http.server`로 **8100번 포트**에서 이 폴더를 보여 준다.
- root가 아닌 `www-data` 계정으로 실행한다.
- 죽으면 2초 뒤에 다시 켜진다.
- 부팅하면 자동으로 켜진다.

## 과제 2. 되살아나는지 증명하기

서비스를 강제로 죽인 뒤 PID가 바뀌는 것을 확인하고, `~/ops-lab/04/pid.txt`에 이렇게 적으세요.

```text
before=죽이기 전 PID
after=다시 켜진 뒤 PID
```

## 과제 3. 고장 난 서비스 진단하기

아래를 그대로 쳐서 고장 난 서비스를 만드세요.

```text
sudo tee /etc/systemd/system/sick.service <<'EOF'
[Service]
User=www-data
WorkingDirectory=/opt/sick
ExecStart=/usr/bin/python3 -m http.server 8101
EOF
sudo systemctl daemon-reload
sudo systemctl start sick
```

1. 로그에서 원인을 찾아 `~/ops-lab/04/diagnosis.txt`에 적으세요. 로그에 나온 `status=` 값을 꼭 넣으세요.
2. 고쳐서 켜지게 만드세요. (`curl localhost:8101`이 응답하면 성공)

## 자동 채점

```text
bash ~/course/docs/bootcamp/check.sh 4
```

## 확인 문제

1. `start`와 `enable`의 차이는?
2. `kill`과 `kill -9`의 차이는? 왜 `-9`를 먼저 쓰지 않나요?
3. `Restart=always`가 있으면 고장을 몰라도 될까요?
4. 디스크가 100% 찼습니다. 어떤 순서로 확인하겠습니까?
5. 서비스 설정 파일을 고쳤는데 반영이 안 됩니다. 무엇을 빠뜨렸을까요?

---
---

# 정답

## 과제 1

```bash
sudo mkdir -p /opt/notice
echo "notice ok" | sudo tee /opt/notice/index.html
sudo tee /etc/systemd/system/notice.service <<'EOF'
[Unit]
Description=Company notice page
After=network.target

[Service]
User=www-data
WorkingDirectory=/opt/notice
ExecStart=/usr/bin/python3 -m http.server 8100
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now notice
sleep 1
curl http://localhost:8100
```

## 과제 2

`$(명령)`은 명령의 결과를 그 자리에 넣습니다. 눈으로 보고 `nano`로 적어도 됩니다.

```bash
mkdir -p ~/ops-lab/04
echo "before=$(systemctl show -p MainPID --value notice)" > ~/ops-lab/04/pid.txt
sudo systemctl kill -s SIGKILL notice
sleep 4
echo "after=$(systemctl show -p MainPID --value notice)" >> ~/ops-lab/04/pid.txt
cat ~/ops-lab/04/pid.txt
```

## 과제 3

`journalctl -u sick`을 보면 `Changing to the requested working directory failed`와 `status=200/CHDIR`이 나옵니다. `/opt/sick` 폴더가 없는 것이 원인입니다.

```bash
sudo tee /etc/systemd/system/sick.service <<'EOF'
[Service]
User=www-data
WorkingDirectory=/opt/sick
ExecStart=/usr/bin/python3 -m http.server 8101
EOF
sudo systemctl daemon-reload
sudo systemctl start sick
sleep 1
sudo journalctl -u sick -n 10 --no-pager
echo "status=200/CHDIR: WorkingDirectory로 적은 /opt/sick 폴더가 없어서 시작하지 못했다." > ~/ops-lab/04/diagnosis.txt
sudo mkdir -p /opt/sick
sudo systemctl restart sick
sleep 1
curl -s http://localhost:8101 | head -n 3
```

## 확인 문제

1. `start`는 지금 켜는 것, `enable`은 부팅 때 켜지게 등록하는 것입니다.
2. `kill`은 정리하고 끝낼 기회를 주고, `-9`는 즉시 강제 종료합니다. `-9`를 쓰면 저장 중이던 데이터가 깨질 수 있습니다.
3. 안 됩니다. 계속 죽고 살아나기를 반복하면 사용자는 끊김을 겪습니다. 재시작은 응급 처치이고, 원인은 로그에서 찾아야 하며, 죽었다는 사실을 알려 줄 알림도 필요합니다. (15단계)
4. `df -h`로 어느 디스크인지 → `sudo du -sh /* | sort -h`처럼 큰 폴더를 따라가며 → 대개 로그 → 왜 커졌는지 확인하고, 지워도 되는 것만 지웁니다.
5. `sudo systemctl daemon-reload`와 `restart`입니다.

➡️ 다음: [05. 네트워크](../05-network/study.md)
