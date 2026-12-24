# 04. 프로세스, 서비스, 로그

## 이번에 배울 것
- 실행 중인 프로그램을 보고 멈추는 방법
- 프로그램을 **서비스**로 등록해 항상 켜 두는 방법 (systemd)
- 고장 났을 때 로그에서 이유를 찾는 방법

---

## 1. 프로그램과 프로세스

- **프로그램**: 디스크에 저장된 파일. 요리책과 같습니다.
- **프로세스**: 실행 중인 프로그램. 지금 하고 있는 요리입니다. 번호(**PID**)가 붙습니다.

```bash
ps aux | head -n 5          # 실행 중인 모든 프로세스
sleep 300 &                 # &: 뒤에서 실행
pgrep -a sleep              # 이름으로 PID 찾기
pkill sleep                 # 이름으로 멈추기
top                         # 실시간 현황 (q로 나가기)
```

`top`에서 볼 것은 세 가지입니다.

| 항목 | 뜻 |
|---|---|
| load average | 일을 하거나 기다리는 작업 수의 평균. `nproc`(CPU 개수)보다 계속 크면 밀리고 있다는 신호 |
| %CPU | 누가 CPU를 많이 쓰나 |
| %MEM | 누가 메모리를 많이 쓰나 |

**신호:** `kill PID`는 "정리하고 끝내 주세요"(SIGTERM)이고, `kill -9 PID`는 "지금 당장 강제 종료"(SIGKILL)입니다.
`-9`는 저장할 틈도 주지 않으니 마지막 수단입니다.

메모리와 디스크는 이렇게 봅니다.

```bash
free -h         # 메모리. available(더 쓸 수 있는 양)을 본다
df -h           # 디스크. Use%가 100이면 서비스가 멈춘다
du -sh ~/*      # 어느 폴더가 큰가
```

## 2. 왜 서비스가 필요한가

터미널에서 직접 켠 프로그램에는 문제가 있습니다. 창을 닫으면 꺼지고, 서버가 재부팅되면 안 켜지고, 오류로 죽으면 그대로입니다.
**systemd**는 이런 프로그램을 맡아 돌보는 관리자입니다. systemd가 맡은 프로그램을 **서비스**라고 합니다.

```bash
systemctl is-system-running      # running 또는 degraded면 systemd가 켜져 있음
```

> `System has not been booted with systemd`가 나오면 `/etc/wsl.conf`에 아래 두 줄을 넣고,
> PowerShell에서 `wsl --shutdown` 후 Ubuntu를 다시 엽니다.
> ```text
> [boot]
> systemd=true
> ```

| 명령 | 뜻 |
|---|---|
| `systemctl status 이름` | 지금 상태와 최근 로그 |
| `sudo systemctl start 이름` | 지금 켜기 |
| `sudo systemctl stop 이름` | 지금 끄기 |
| `sudo systemctl restart 이름` | 껐다 켜기 |
| `sudo systemctl enable 이름` | **부팅할 때** 켜지게 등록 (지금 켜지는 않음) |
| `sudo systemctl enable --now 이름` | 등록하고 지금도 켜기 |

`start`와 `enable`은 서로 다른 일입니다. 둘을 헷갈려서 "어제는 됐는데 재부팅하니 안 돼요"가 생깁니다.

## 3. 서비스 직접 만들기

아주 작은 웹 서버를 서비스로 만들어 봅시다. 파이썬에 들어 있는 기능이라 코드는 필요 없습니다.

```bash
sudo mkdir -p /opt/demo
echo "service demo" | sudo tee /opt/demo/index.html
sudo tee /etc/systemd/system/demo.service <<'EOF'
[Unit]
Description=Demo web server
After=network.target

[Service]
User=www-data
WorkingDirectory=/opt/demo
ExecStart=/usr/bin/python3 -m http.server 8001
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload          # 설정 파일이 바뀌었다고 알리기
sudo systemctl enable --now demo
sleep 1
curl http://localhost:8001            # service demo
```

> `sudo echo 글 > /etc/파일`은 실패합니다. `>`는 sudo가 아니라 내 셸이 처리하기 때문입니다. 그래서 `| sudo tee 파일`을 씁니다.

| 줄 | 뜻 |
|---|---|
| `After=network.target` | 네트워크 준비 뒤에 시작 |
| `User=www-data` | 관리자가 아닌 계정으로 실행 (최소 권한). `www-data`는 Ubuntu에 미리 있는 웹 서비스용 계정 |
| `ExecStart=` | 실행할 명령. **전체 경로**로 적는다 |
| `Restart=always` | 죽으면 다시 켠다 |
| `WantedBy=multi-user.target` | `enable`하면 부팅 때 켜진다 |

죽여 보고 다시 살아나는지 봅시다.

```bash
systemctl show -p MainPID demo        # 지금 PID
sudo systemctl kill -s SIGKILL demo   # 강제로 죽이기
sleep 3
systemctl show -p MainPID demo        # PID가 바뀌었다 = 새로 켜졌다
curl http://localhost:8001
```

## 4. 로그 보기: journalctl

systemd가 맡은 서비스의 로그는 한곳에 모입니다.

```bash
sudo journalctl -u demo -n 20 --no-pager         # demo의 최근 20줄
sudo journalctl -u demo --since "10 min ago" --no-pager
```

실시간으로 볼 때는 `journalctl -u demo -f`, 멈출 때는 `Ctrl + C`입니다.
`sudo` 없이 치면 권한에 따라 일부만 보일 수 있습니다.

## 5. 서비스가 안 켜질 때

1. `systemctl status 이름`: 상태가 `failed`인가, `activating`을 반복하는가
2. `journalctl -u 이름 -n 50`: **마지막 오류 문장** 찾기
3. 파일 경로, 사용자 권한, 포트 겹침 확인
4. 설정을 고쳤다면 `sudo systemctl daemon-reload` 후 `restart`

| 로그에 나온 말 | 흔한 원인 |
|---|---|
| `status=203/EXEC` | `ExecStart`의 프로그램 경로가 틀렸거나 실행 권한이 없음 |
| `status=200/CHDIR` | `WorkingDirectory` 폴더가 없음 |
| `status=217/USER` | `User`에 적은 계정이 없음 |
| `Address already in use` | 다른 프로그램이 같은 포트를 쓰는 중 |

연습이 끝나면 정리합니다.

```bash
sudo systemctl disable --now demo
sudo rm /etc/systemd/system/demo.service
sudo rm -r /opt/demo
sudo systemctl daemon-reload
```

---

## 한 줄 요약
서비스로 등록하면 systemd가 켜 주고, 되살려 주고, 로그를 모아 준다. 안 켜지면 status와 journalctl부터 본다.

➡️ [실습과제](lab.md)
