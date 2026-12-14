# 06. 리눅스 서버 기초

## 이번에 배울 것

- 리눅스 **디렉터리 구조**와 파일을 다루는 **기본 명령어**
- **사용자·권한(rwx, chmod, chown)**, **프로세스와 서비스(systemctl)**, **로그** 보기
- 현장 점검에 필요한 **디스크·메모리·네트워크 확인 명령어**와 패키지 관리

> 실습 환경: VirtualBox에 Rocky Linux(또는 Ubuntu Server)를 설치하거나, 윈도우라면 **WSL**을 쓰면 됩니다.
> 이 문서의 명령어는 대부분 두 계열(RHEL 계열 / Debian·Ubuntu 계열)에서 똑같이 동작하며, 다른 부분은 따로 표시했습니다.

---

## 1. 리눅스와 배포판

- **리눅스 커널** 위에 여러 프로그램을 묶어 배포한 것을 **배포판(Distribution)** 이라고 한다.
- 기업 서버에서 많이 보는 배포판

| 계열 | 배포판 | 패키지 관리 |
|---|---|---|
| **RHEL 계열** | Red Hat Enterprise Linux, Rocky Linux, AlmaLinux, (구) CentOS | `dnf` (예전 `yum`), `.rpm` |
| **Debian 계열** | Ubuntu Server, Debian | `apt`, `.deb` |

- 서버는 보통 화면(GUI) 없이 **터미널(CLI)** 로, 원격에서는 **SSH(22번 포트)** 로 접속한다.

```bash
ssh 사용자명@서버IP          # 예: ssh admin@192.168.10.20
```

---

## 2. 디렉터리 구조 — "모든 것은 / 아래에 있다"

윈도우는 C:, D: 드라이브로 나뉘지만 리눅스는 **최상위 `/`(루트)** 하나에서 모든 것이 시작됩니다.

| 경로 | 용도 |
|---|---|
| `/` | 최상위(루트) 디렉터리 |
| `/etc` | **설정 파일** (네트워크, 사용자, 서비스 설정) ← 가장 자주 봄 |
| `/var/log` | **로그 파일** ← 장애 분석 때 가장 먼저 봄 |
| `/home` | 일반 사용자의 홈 디렉터리 (`/home/kim`) |
| `/root` | 관리자(root)의 홈 디렉터리 |
| `/bin`, `/usr/bin` | 일반 명령어 프로그램 |
| `/sbin`, `/usr/sbin` | 관리자용 명령어 |
| `/dev` | 장치 파일 (디스크 `/dev/sda`, `/dev/nvme0n1`) |
| `/proc` | 커널·프로세스 정보를 보여 주는 가상 파일 (`/proc/cpuinfo`) |
| `/tmp` | 임시 파일 (재부팅 시 지워질 수 있음) |
| `/boot` | 부팅에 필요한 커널 파일 |
| `/mnt`, `/media` | 다른 디스크·USB를 연결(마운트)하는 곳 |
| `/opt` | 추가로 설치한 프로그램 |

- **절대 경로**: `/`부터 시작 (`/etc/hosts`)
- **상대 경로**: 지금 위치 기준 (`./script.sh`, `../log`)
- `~` = 내 홈 디렉터리, `.` = 현재 디렉터리, `..` = 상위 디렉터리

---

## 3. 기본 명령어

### 이동·확인

| 명령어 | 뜻 | 예 |
|---|---|---|
| `pwd` | 현재 위치 출력 | |
| `ls` | 목록 보기 | `ls -l`(자세히), `ls -a`(숨김 파일 포함), `ls -lh`(용량 읽기 쉽게) |
| `cd` | 디렉터리 이동 | `cd /var/log`, `cd ..`, `cd ~` |

### 파일·디렉터리 다루기

| 명령어 | 뜻 | 예 |
|---|---|---|
| `mkdir` | 디렉터리 만들기 | `mkdir -p /data/backup` (중간 경로까지) |
| `touch` | 빈 파일 만들기 | `touch test.txt` |
| `cp` | 복사 | `cp a.conf a.conf.bak`, `cp -r 폴더 새폴더` |
| `mv` | 이동 / 이름 변경 | `mv old.txt new.txt` |
| `rm` | 삭제 (**휴지통 없음!**) | `rm file`, `rm -r 폴더` |

> ⚠️ **설정 파일을 고치기 전에는 반드시 백업**: `cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak.20261214`
> ⚠️ `rm -rf` 는 확인 없이 지웁니다. 경로를 두 번 확인하세요.

### 파일 내용 보기·찾기

| 명령어 | 뜻 | 예 |
|---|---|---|
| `cat` | 전체 출력 | `cat /etc/hosts` |
| `less` | 페이지 단위로 보기 (q로 종료, /로 검색) | `less /var/log/messages` |
| `head` / `tail` | 앞 / 뒤 일부 | `tail -n 50 파일`, **`tail -f 로그`(실시간으로 계속 보기)** |
| `grep` | 문자열 검색 | `grep -i error /var/log/messages`, `grep -r "Listen" /etc/httpd/` |
| `find` | 파일 찾기 | `find / -name "*.conf"`, `find /var/log -size +100M` |
| `wc -l` | 줄 수 세기 | |

### 파이프(`|`)와 리다이렉션(`>`)

```bash
ps aux | grep nginx            # 앞 명령의 결과를 뒤 명령에 넘김
dmesg | tail -n 20
ls -l > list.txt               # 결과를 파일에 저장 (덮어쓰기)
echo "추가" >> list.txt         # 파일 끝에 추가
명령어 2> error.log             # 오류 메시지만 파일로
```

### 편집기 vi(vim) 최소 사용법

서버에는 거의 항상 `vi` 가 있습니다. 이것만 알면 됩니다.

| 키 | 동작 |
|---|---|
| `i` | 입력 모드 시작 |
| `Esc` | 명령 모드로 돌아가기 |
| `:w` | 저장 |
| `:q` | 종료 / `:q!` 저장하지 않고 강제 종료 |
| `:wq` | 저장 후 종료 |
| `/단어` | 검색 (n: 다음) |
| `dd` / `u` | 한 줄 삭제 / 되돌리기 |

### 도움말

`man 명령어` (매뉴얼), `명령어 --help`

---

## 4. 사용자와 권한

### 사용자

- **root**: 모든 권한을 가진 관리자. 직접 로그인보다 일반 계정 + **`sudo`** 사용 권장
- 사용자 정보: `/etc/passwd`, 암호(암호화된 값): `/etc/shadow`, 그룹: `/etc/group`

```bash
sudo useradd -m kim          # 사용자 생성 (-m: 홈 디렉터리 생성)
sudo passwd kim              # 암호 설정
sudo usermod -aG wheel kim   # wheel 그룹 추가 (RHEL 계열에서 sudo 허용, Ubuntu는 sudo 그룹)
id kim                       # 사용자·그룹 확인
whoami                       # 지금 나는 누구?
su - kim                     # 다른 사용자로 전환
```

### 파일 권한 읽기

```
$ ls -l /etc/hosts
-rw-r--r--. 1 root root 158 Dec 14 10:00 /etc/hosts
│└┬┘└┬┘└┬┘    └┬─┘ └┬─┘
│ │  │  │      │    └ 소유 그룹
│ │  │  │      └ 소유자
│ │  │  └ 기타 사용자(others) 권한
│ │  └ 그룹(group) 권한
│ └ 소유자(user) 권한
└ 파일 종류: - 일반 파일, d 디렉터리, l 링크
```

| 권한 | 문자 | 숫자 | 파일에서 | 디렉터리에서 |
|---|---|---|---|---|
| 읽기 | r | **4** | 내용 보기 | 목록 보기 |
| 쓰기 | w | **2** | 내용 수정 | 안에 파일 만들기·지우기 |
| 실행 | x | **1** | 프로그램 실행 | 안으로 들어가기(cd) |

숫자는 더해서 씁니다: `rwx` = 4+2+1 = 7, `rw-` = 6, `r-x` = 5, `r--` = 4

```bash
chmod 755 script.sh     # rwxr-xr-x : 소유자 모두, 나머지 읽기·실행
chmod 644 config.txt    # rw-r--r-- : 소유자 읽기·쓰기, 나머지 읽기
chmod 600 id_rsa        # rw------- : 소유자만 (SSH 개인키는 반드시 600)
chmod u+x run.sh        # 소유자에게 실행 권한 추가
chown kim:dev file      # 소유자 kim, 그룹 dev로 변경
chown -R www:www /var/www   # 하위 전체
```

---

## 5. 프로세스와 서비스

### 프로세스

**프로세스** = 실행 중인 프로그램. 각각 고유 번호 **PID** 를 가진다.

```bash
ps aux                  # 모든 프로세스
ps aux | grep java      # 특정 프로세스 찾기
top                     # 실시간 CPU·메모리 사용량 (q로 종료). htop이 있으면 더 보기 편함
kill 1234               # PID 1234에 종료 요청 (SIGTERM, 정상 종료)
kill -9 1234            # 강제 종료 (SIGKILL) — 최후의 수단, 데이터 손상 가능
```

### 서비스 관리 — systemd / systemctl

웹 서버·DB처럼 백그라운드에서 계속 도는 프로그램을 **서비스(데몬)** 라고 하며, 요즘 리눅스는 **systemd** 가 관리합니다.

```bash
systemctl status sshd        # 상태 확인 (active (running) 인지, 최근 로그)
systemctl start nginx        # 시작
systemctl stop nginx         # 중지
systemctl restart nginx      # 재시작
systemctl reload nginx       # 설정만 다시 읽기 (서비스 끊김 최소)
systemctl enable nginx       # 부팅 시 자동 시작 등록
systemctl disable nginx      # 자동 시작 해제
systemctl is-enabled nginx
systemctl list-units --type=service --state=failed    # 실패한 서비스 목록
```

> `start` 는 **지금** 켜는 것, `enable` 은 **재부팅 후에도** 켜지게 하는 것. 둘 다 해야 하는 경우가 많습니다.
> (`systemctl enable --now nginx` 로 한 번에)

---

## 6. 로그 보기

| 위치/명령 | 내용 |
|---|---|
| `journalctl` | systemd가 모은 전체 로그 |
| `journalctl -u nginx` | 특정 서비스 로그 |
| `journalctl -f` | 실시간 로그 |
| `journalctl -p err -b` | 이번 부팅 이후의 오류(err) 이상 로그 |
| `/var/log/messages` (RHEL) / `/var/log/syslog` (Ubuntu) | 일반 시스템 로그 |
| `/var/log/secure` (RHEL) / `/var/log/auth.log` (Ubuntu) | 로그인·인증 로그 (SSH 접속 실패 등) |
| `dmesg` | 커널 메시지 (디스크·NIC 등 **하드웨어 오류**) |
| `last` / `lastb` | 로그인 성공 / 실패 기록 |

---

## 7. 시스템 상태 점검 명령어

| 확인 대상 | 명령어 | 볼 것 |
|---|---|---|
| OS 버전 | `cat /etc/os-release`, `uname -r`(커널) | |
| 가동 시간·부하 | `uptime` | load average (1·5·15분 평균). CPU 코어 수보다 계속 높으면 과부하 |
| CPU 정보 | `lscpu`, `nproc` | 코어 수 |
| 메모리 | `free -h` | **available** 값이 실제 쓸 수 있는 여유 메모리 |
| 디스크 용량 | `df -h` | Use% 가 90% 이상인 파일시스템 |
| inode 사용량 | `df -i` | 용량이 남았는데 파일을 못 만들면 inode 고갈 의심 |
| 폴더별 용량 | `du -sh /var/log/*` | 무엇이 공간을 차지하는지 |
| 디스크 목록 | `lsblk`, `blkid`(UUID) | 디스크·파티션 구조 |
| 하드웨어 | `lspci`, `lsusb`, `dmidecode`(시리얼·모델, root) | |

### 디스크 추가와 자동 마운트 (02장 연결)

```bash
lsblk                                   # 새 디스크 /dev/sdb 확인
sudo parted /dev/sdb mklabel gpt        # GPT 파티션 테이블
sudo parted /dev/sdb mkpart primary xfs 0% 100%
sudo mkfs.xfs /dev/sdb1                 # 파일시스템 생성
sudo mkdir /data
sudo mount /dev/sdb1 /data
sudo blkid /dev/sdb1                    # UUID 확인
# /etc/fstab 에 한 줄 추가 (재부팅 후 자동 마운트)
# UUID=xxxx-xxxx  /data  xfs  defaults  0 0
sudo mount -a                           # fstab 오류 없는지 반드시 테스트!
```

> ⚠️ `/etc/fstab` 에 오타가 있으면 **서버가 부팅하지 못할 수 있습니다.** 수정 후 꼭 `mount -a` 로 확인하세요.

---

## 8. 네트워크 설정과 확인

```bash
ip addr                      # IP 주소 (ip a)
ip route                     # 라우팅 테이블, default via = 기본 게이트웨이
cat /etc/resolv.conf         # DNS 서버
ss -tulnp                    # 열려 있는(Listen) 포트와 프로그램
ping -c 4 8.8.8.8
curl -I http://localhost     # 웹 서비스 응답 확인
hostnamectl                  # 호스트 이름 확인/변경
```

### IP 설정 (NetworkManager, RHEL 계열·최근 Ubuntu 데스크톱)

```bash
nmcli connection show
sudo nmcli connection modify ens192 ipv4.method manual \
  ipv4.addresses 192.168.10.20/24 ipv4.gateway 192.168.10.1 ipv4.dns 192.168.10.5
sudo nmcli connection up ens192
```

Ubuntu Server는 보통 **netplan**(`/etc/netplan/*.yaml` 수정 후 `sudo netplan apply`)을 씁니다.

### 방화벽

| 계열 | 도구 | 예 |
|---|---|---|
| RHEL | `firewalld` | `sudo firewall-cmd --permanent --add-service=http` → `sudo firewall-cmd --reload` |
| Ubuntu | `ufw` | `sudo ufw allow 80/tcp`, `sudo ufw status` |

> 서비스는 정상인데 외부에서 접속이 안 되면 **방화벽**을 의심하세요. `ss -tulnp` 에서
> `127.0.0.1:포트` 로만 Listen 중이면 외부 접속을 받지 않는 설정입니다(`0.0.0.0:포트` 여야 외부 접속 가능).

### SELinux (RHEL 계열)

추가 보안 장치. 설정이 맞는데도 "Permission denied" 가 나면 의심합니다. `getenforce` 로 상태 확인.
문제를 피하려고 무작정 끄지 말고, 로그(`/var/log/audit/audit.log`)를 확인해 올바른 정책을 적용하는 것이 원칙입니다.

---

## 9. 패키지 관리

| 작업 | RHEL 계열 (dnf) | Ubuntu (apt) |
|---|---|---|
| 목록 갱신 | (자동) | `sudo apt update` |
| 설치 | `sudo dnf install nginx` | `sudo apt install nginx` |
| 삭제 | `sudo dnf remove nginx` | `sudo apt remove nginx` |
| 전체 업데이트 | `sudo dnf update` | `sudo apt upgrade` |
| 설치 여부 확인 | `rpm -qa \| grep nginx` | `dpkg -l \| grep nginx` |

---

## 10. 압축·전송·예약 작업

```bash
tar -czvf backup.tar.gz /etc        # 압축 (c 만들기, z gzip, v 진행 표시, f 파일명)
tar -xzvf backup.tar.gz             # 풀기
scp file.txt admin@192.168.10.20:/tmp/    # SSH로 파일 복사
rsync -av /data/ backup:/data/      # 바뀐 것만 동기화
crontab -e                          # 예약 작업 편집
# 분 시 일 월 요일 명령
# 0 2 * * * /opt/scripts/backup.sh   ← 매일 새벽 2시
```

---

## 이 저장소에서 찾아보기

- [scripts/setup.sh](../../../scripts/setup.sh): 이 장의 명령어로 서버 준비를 자동화한 셸 스크립트입니다. 한 줄씩 읽으며 무슨 뜻인지 해석해 보세요.
- [scripts/failover-test/03-cpu-exhaustion.sh](../../../scripts/failover-test/03-cpu-exhaustion.sh)와 [CPU 고갈 테스트 결과](../../incident-reports/2026-09-13-cpu-exhaustion-test.md): `top`·`uptime` 의 load average가 실제 장애에서 어떻게 보이는지 확인할 수 있습니다.

## 한 줄 요약

> 설정은 **/etc**, 로그는 **/var/log**(또는 `journalctl`). 권한은 **r=4, w=2, x=1** 을 더한 숫자(755, 644, 600).
> 서비스는 **`systemctl status/start/enable`**, 상태 점검은 **`df -h`, `free -h`, `uptime`, `ss -tulnp`, `ip a`**.
> 설정 파일은 **고치기 전에 백업**, fstab은 **고친 뒤 `mount -a`**.
