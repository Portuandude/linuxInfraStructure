# 06. 리눅스 서버 기초 — 문제집

> 먼저 답을 적고 나서 `▶ 정답과 해설` 을 열어 보세요. 학습 문서: [study.md](study.md)
> 가능하면 가상머신·WSL에서 직접 명령어를 쳐 보며 확인하세요.

## A. 객관식

**1.** 리눅스에서 시스템 **설정 파일**이 주로 저장되는 디렉터리는?

① /bin ② /etc ③ /var/log ④ /home

<details><summary>▶ 정답과 해설</summary>

**정답: ②** /etc. 로그는 /var/log, 사용자 홈은 /home, 명령어 프로그램은 /bin.
</details>

**2.** 파일 권한이 `rwxr-x---` 일 때 숫자 표기로 옳은 것은?

① 750 ② 755 ③ 740 ④ 570

<details><summary>▶ 정답과 해설</summary>

**정답: ①** rwx = 4+2+1 = 7, r-x = 4+0+1 = 5, --- = 0 → **750**
</details>

**3.** 로그 파일에 새로 쌓이는 내용을 **실시간으로 계속** 보는 명령어는?

① cat 파일 ② head -f 파일 ③ tail -f 파일 ④ less -r 파일

<details><summary>▶ 정답과 해설</summary>

**정답: ③** `tail -f`. 종료는 Ctrl + C. systemd 서비스라면 `journalctl -u 서비스명 -f` 도 같은 역할.
</details>

**4.** 서버를 재부팅해도 nginx 서비스가 자동으로 시작되게 하는 명령어는?

① systemctl start nginx ② systemctl enable nginx ③ systemctl reload nginx ④ systemctl status nginx

<details><summary>▶ 정답과 해설</summary>

**정답: ②** enable은 부팅 시 자동 시작 등록. start는 **지금 한 번** 켤 뿐이다. 둘 다 하려면 `systemctl enable --now nginx`.
</details>

**5.** 열려 있는(Listen) TCP·UDP 포트와 해당 프로그램을 확인하는 명령어는?

① ip route ② ss -tulnp ③ df -h ④ free -h

<details><summary>▶ 정답과 해설</summary>

**정답: ②** t=TCP, u=UDP, l=Listen 상태만, n=숫자로 표시, p=프로세스 표시. (옛날 명령어 `netstat -tulnp` 도 같은 역할)
</details>

**6.** 다음 중 RHEL 계열(Rocky Linux 등)의 패키지 설치 명령어는?

① apt install ② dnf install ③ dpkg -i ④ brew install

<details><summary>▶ 정답과 해설</summary>

**정답: ②** dnf(예전 yum). apt·dpkg는 Debian/Ubuntu 계열.
</details>

## B. 단답형

**7.** 다음 설명에 맞는 `chmod` 명령을 숫자로 쓰시오.

(a) 소유자만 읽고 쓸 수 있고 다른 사람은 아무 권한 없음 (SSH 개인키)
(b) 소유자는 모든 권한, 그룹과 기타는 읽기·실행만 (스크립트)
(c) 소유자는 읽기·쓰기, 그룹과 기타는 읽기만 (일반 설정 파일)

<details><summary>▶ 정답과 해설</summary>

(a) `chmod 600 파일` (b) `chmod 755 파일` (c) `chmod 644 파일`
</details>

**8.** `/var/log` 아래에서 100 MB보다 큰 파일을 찾는 명령어를 쓰시오.

<details><summary>▶ 정답과 해설</summary>

`find /var/log -type f -size +100M`

참고: `du -sh /var/log/* | sort -h` 로 폴더별 용량을 크기순으로 볼 수도 있다.
</details>

**9.** `/var/log/messages` 에서 대소문자 구분 없이 "error" 가 들어간 줄만 찾는 명령어는?

<details><summary>▶ 정답과 해설</summary>

`grep -i error /var/log/messages`

`-i` 는 대소문자 무시. 줄 수만 세려면 `grep -ic error /var/log/messages`.
</details>

**10.** vi 편집기에서 수정한 내용을 저장하지 않고 강제로 나가는 명령은?

<details><summary>▶ 정답과 해설</summary>

`Esc` → `:q!`
</details>

**11.** `free -h` 결과에서 "free" 값은 작은데 "available" 값은 크다. 메모리가 부족한 것인가?

<details><summary>▶ 정답과 해설</summary>

**아니다.** 리눅스는 남는 메모리를 디스크 캐시(buff/cache)로 적극 활용하기 때문에 free가 작게 보인다. 캐시는 필요하면 즉시 반환되므로 **실제로 쓸 수 있는 여유 메모리는 available 값**을 봐야 한다.

메모리 부족은 available이 매우 작고, swap 사용량이 계속 늘거나, `dmesg`/로그에 **OOM Killer**(메모리 부족으로 프로세스 강제 종료) 메시지가 보일 때 의심한다.
</details>

**12.** `/etc/fstab` 을 수정한 직후 반드시 실행해야 하는 명령어와 그 이유는?

<details><summary>▶ 정답과 해설</summary>

`sudo mount -a`

fstab에 적힌 내용을 지금 마운트해 보면서 **오타·잘못된 UUID 등 오류가 없는지 미리 확인**하는 것이다. 오류가 있는 채로 재부팅하면 서버가 부팅 중 멈춰(응급 모드) 현장에서 콘솔로 복구해야 할 수 있다.
</details>

## C. 현장 상황형

**13.** 고객이 "웹 서버가 안 열린다"고 한다. 서버에 SSH로 접속했다. 확인할 명령어를 순서대로 3~5개 쓰고 각각 무엇을 보는지 쓰시오.

<details><summary>▶ 정답과 해설</summary>

**모범 답안 예:**

1. `systemctl status nginx` — 서비스가 active (running)인지, 실패했다면 마지막 오류 메시지
2. `journalctl -u nginx -n 50` (또는 `/var/log/nginx/error.log`) — 왜 실패했는지 로그
3. `ss -tulnp | grep :80` — 80/443 포트로 Listen 중인지, `0.0.0.0` 인지 `127.0.0.1` 인지
4. `curl -I http://localhost` — 서버 자신에서는 응답이 오는지 (오면 서비스는 정상 → 네트워크·방화벽 문제)
5. `firewall-cmd --list-all` (또는 `ufw status`) — 방화벽에서 포트가 열려 있는지
6. (추가) `df -h` — 디스크가 가득 차서 서비스가 죽었을 가능성
</details>

**14.** 애플리케이션이 "No space left on device" 오류를 낸다. `df -h` 로 봤더니 `/` 가 100%다. 원인을 찾고 조치하는 순서를 쓰시오.

<details><summary>▶ 정답과 해설</summary>

1. `du -sh /* 2>/dev/null | sort -h` → 어느 디렉터리가 큰지 확인, 점점 좁혀 들어감 (대부분 `/var/log`, 애플리케이션 로그, 백업 파일, 코어 덤프)
2. 지워도 되는 파일인지 **고객·담당자와 확인** 후 정리 (오래된 로그 압축·이동·삭제). 사용 중인 로그는 `rm` 대신 `> 파일명`(내용 비우기)을 쓰는 것이 안전.
3. 삭제했는데 공간이 안 줄면 → 프로세스가 지워진 파일을 아직 열고 있는 것. `lsof | grep deleted` 로 확인 후 해당 서비스 재시작
4. 용량은 남았는데 오류가 나면 `df -i` 로 **inode 고갈**(작은 파일이 너무 많음) 확인
5. 재발 방지: **logrotate** 설정(로그 자동 순환·압축), 디스크 사용률 모니터링 알림(예: 80% 경고)
</details>

**15.** 신규 서버에 SSH 접속이 안 된다는 연락을 받았다. 콘솔(BMC 원격 콘솔)로 서버에 들어갔다. 확인할 항목을 쓰시오.

<details><summary>▶ 정답과 해설</summary>

- `ip a` — IP가 제대로 설정되어 있고 인터페이스가 UP인지
- `ip route` — 기본 게이트웨이가 맞는지, `ping 게이트웨이` 로 통신 확인
- `systemctl status sshd` — SSH 서비스 동작 여부
- `ss -tlnp | grep :22` — 22번 포트 Listen 여부 (포트를 바꿨을 수도 있음, `/etc/ssh/sshd_config` 의 Port 확인)
- 방화벽(`firewall-cmd --list-all` / `ufw status`)에서 ssh 허용 여부
- `/var/log/secure`(RHEL) 또는 `/var/log/auth.log`(Ubuntu) — 접속 시도가 들어오는데 인증 실패인지, 아예 안 들어오는지
- 사용자 측 접속 정보(IP, 포트, 계정)가 맞는지, root 직접 로그인이 금지(`PermitRootLogin no`)된 것은 아닌지
</details>

**16.** 다음 명령의 의미를 해석하시오: `0 3 * * 0 /opt/scripts/backup.sh`

<details><summary>▶ 정답과 해설</summary>

crontab 형식 `분 시 일 월 요일 명령` → **매주 일요일(0) 새벽 3시 0분**에 `/opt/scripts/backup.sh` 를 실행한다.

(요일: 0과 7 = 일요일, 1 = 월요일 … 6 = 토요일)
</details>

**17.** 서버의 load average가 `uptime` 에서 `12.5, 11.8, 10.2` 로 나왔다. CPU 코어가 4개라면 어떤 상태이며 무엇을 확인해야 하는가?

<details><summary>▶ 정답과 해설</summary>

load average는 1·5·15분 평균으로 "CPU를 쓰거나 기다리는 작업 수"에 가깝다. 코어 4개에서 10~12가 **15분 동안 계속** 유지되면 처리 능력의 약 3배 일이 밀려 있는 **과부하** 상태다.

확인할 것:
- `top` — CPU를 많이 쓰는 프로세스, `wa`(I/O 대기) 값이 높은지
- `wa` 가 높으면 CPU가 아니라 **디스크 I/O 병목** 의심 (`iostat -x 1`, `dmesg` 에 디스크 오류)
- 메모리 부족으로 swap을 많이 쓰고 있는지 (`free -h`, `vmstat 1`)
- 언제부터 높아졌는지 모니터링 그래프와 비교 → 배치 작업·트래픽 증가·장애 여부 판단
</details>
