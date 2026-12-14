# 07. 윈도우 서버 기초

## 이번에 배울 것

- 윈도우 서버의 **역할(Role)과 기능(Feature)**, 관리 도구(서버 관리자, MMC, PowerShell)
- 회사 계정을 한곳에서 관리하는 **Active Directory**, 그리고 **DNS·DHCP·파일 서버** 역할
- 장애 분석의 출발점인 **이벤트 뷰어**, 원격 접속(**RDP**), 현장에서 쓰는 **명령어**

> 실습 환경: Microsoft 평가판 센터에서 **Windows Server 180일 평가판**을 받아 VirtualBox/Hyper-V에 설치할 수 있습니다.

---

## 1. 윈도우 서버란?

- 기업용 윈도우 운영체제. 2026년 현재 현장에서는 **Windows Server 2016 / 2019 / 2022 / 2025** 가 섞여 있다.
- 에디션: **Standard**(일반), **Datacenter**(가상화를 많이 쓰는 환경)
- 설치 옵션
  - **Desktop Experience(GUI 포함)**: 화면이 있는 일반 설치
  - **Server Core**: 화면 없이 명령어로만 관리. 가볍고 보안 패치가 적음

### 리눅스와 비교

| 항목 | 리눅스 | 윈도우 서버 |
|---|---|---|
| 원격 접속 | SSH (22) | **RDP 원격 데스크톱 (3389)**, PowerShell 원격(WinRM) |
| 설정 저장 | /etc의 텍스트 파일 | **레지스트리**, GUI 관리 도구 |
| 서비스 관리 | systemctl | **services.msc**, `Get-Service` |
| 로그 | /var/log, journalctl | **이벤트 뷰어** (eventvwr.msc) |
| 명령줄 | bash | **PowerShell**, cmd |
| 파일 공유 | NFS | **SMB (445)** |

---

## 2. 관리 도구

| 도구 | 실행 이름 | 용도 |
|---|---|---|
| **서버 관리자** | ServerManager | 역할·기능 추가, 서버 상태 한눈에 보기 |
| **컴퓨터 관리** | compmgmt.msc | 디스크 관리, 로컬 사용자, 서비스, 이벤트 뷰어 모음 |
| 서비스 | services.msc | 서비스 시작/중지, 시작 유형(자동/수동/사용 안 함) |
| **이벤트 뷰어** | eventvwr.msc | 로그 확인 |
| 디스크 관리 | diskmgmt.msc | 디스크 초기화(MBR/GPT), 볼륨 생성, 드라이브 문자 |
| 장치 관리자 | devmgmt.msc | 드라이버 상태 (노란 느낌표 = 드라이버 문제) |
| 작업 관리자 | taskmgr | CPU·메모리·디스크·네트워크 사용량, 프로세스 |
| 리소스 모니터 | resmon | 어떤 프로세스가 디스크·네트워크를 많이 쓰는지 자세히 |
| 성능 모니터 | perfmon | 성능 카운터 장기 기록 |
| 네트워크 연결 | ncpa.cpl | NIC IP 설정 |
| 시스템 속성 | sysdm.cpl | 컴퓨터 이름, 도메인 가입, 원격 데스크톱 허용 |
| 방화벽 | wf.msc | 고급 방화벽 규칙 |
| **Windows Admin Center** | (웹 브라우저) | 여러 서버를 웹으로 관리하는 최신 도구 |

> `Win + R` → 실행 이름 입력이 가장 빠릅니다.

---

## 3. 역할(Role)과 기능(Feature)

- **역할**: 서버가 다른 컴퓨터에게 제공하는 **주요 서비스** (예: AD DS, DNS, DHCP, 파일 서버, IIS 웹 서버, Hyper-V)
- **기능**: 서버 자신을 돕는 **부가 기능** (예: .NET Framework, 장애 조치 클러스터링, Windows Server 백업, Telnet 클라이언트)
- 추가 방법: 서버 관리자 → **관리 → 역할 및 기능 추가**, 또는 PowerShell

```powershell
Install-WindowsFeature -Name DHCP -IncludeManagementTools
Get-WindowsFeature | Where-Object Installed
```

---

## 4. Active Directory (AD)

회사에 PC 300대와 직원 300명이 있다면, PC마다 계정을 만드는 것은 불가능합니다.
**Active Directory** 는 사용자·컴퓨터·권한을 **중앙에서 한 번에 관리**하는 디렉터리 서비스입니다.

### 핵심 용어

| 용어 | 뜻 | 비유 |
|---|---|---|
| **도메인(Domain)** | AD로 관리되는 하나의 관리 단위 (예: `corp.example.com`) | 회사 |
| **도메인 컨트롤러(DC)** | AD 데이터베이스를 가지고 로그인 인증을 처리하는 서버 | 회사 인사팀 + 출입 관리실 |
| **AD DS** | AD 도메인 서비스, DC가 되려면 설치하는 역할 | |
| **OU(조직 구성 단위)** | 사용자·컴퓨터를 묶는 폴더 (부서별 등) | 부서 |
| **그룹** | 권한을 한꺼번에 주기 위한 사용자 묶음 | 팀 |
| **그룹 정책(GPO)** | OU에 속한 PC·사용자에게 설정을 일괄 적용 (암호 규칙, 화면 잠금, 프린터 배포 등) | 사내 규정 |
| **포리스트(Forest)/트리** | 여러 도메인을 묶는 상위 구조 | 그룹사 |

### 꼭 알아야 할 사실

- AD는 **DNS에 크게 의존**한다. 도메인 PC의 DNS 서버 주소는 **DC(사내 DNS)** 를 가리켜야 한다.
  공유기 DNS나 8.8.8.8을 넣으면 도메인 가입·로그인이 실패한다.
- AD 인증(Kerberos)은 **시간이 5분 이상 어긋나면 실패**한다. 시간 동기화(NTP)가 중요하다.
- DC는 보통 **2대 이상** 두어 이중화한다.
- PC를 도메인에 가입: `sysdm.cpl` → 컴퓨터 이름 → 변경 → 도메인 입력, 또는 `Add-Computer -DomainName corp.example.com`
- 그룹 정책 즉시 적용: `gpupdate /force`, 적용 결과 확인: `gpresult /r`

---

## 5. DNS 서버와 DHCP 서버 역할

03장에서 배운 DNS·DHCP를 윈도우 서버에서 직접 운영합니다.

### DNS 서버

- **정방향 조회 영역**: 이름 → IP (A 레코드)
- **역방향 조회 영역**: IP → 이름 (PTR 레코드)
- AD를 설치하면 보통 DC가 DNS 서버도 겸한다.
- **전달자(Forwarder)**: 사내 DNS가 모르는 외부 도메인은 ISP DNS 등으로 넘겨 조회

### DHCP 서버

| 용어 | 뜻 |
|---|---|
| **범위(Scope)** | 나눠 줄 IP 주소 구간 (예: 192.168.10.100 ~ 192.168.10.200) |
| **제외 범위(Exclusion)** | 범위 안이지만 나눠 주지 않을 주소 (서버·프린터 고정 IP용) |
| **예약(Reservation)** | 특정 MAC 주소에 항상 같은 IP를 줌 (프린터 등) |
| **임대 기간(Lease)** | 주소를 빌려주는 기간 |
| **범위 옵션** | 003 라우터(게이트웨이), 006 DNS 서버, 015 도메인 이름 |

- AD 환경에서는 DHCP 서버를 **AD에 권한 부여(Authorize)** 해야 동작한다.
- 주소가 모자라면(범위 고갈) 새 PC가 169.254.x.x를 받는다 → 임대 현황을 확인한다.

---

## 6. 파일 서버와 권한

- 폴더 공유: 폴더 우클릭 → 속성 → 공유, 접근 경로 `\\서버이름\공유이름` (UNC 경로)
- 권한이 **두 겹**으로 적용된다

| 권한 | 적용 시점 |
|---|---|
| **공유 권한** | 네트워크를 통해 접근할 때만 |
| **NTFS 권한** | 로컬·네트워크 모두 |

- 네트워크로 접근하면 **두 권한 중 더 제한적인(작은) 쪽**이 실제 권한이 된다.
  실무 관례: 공유 권한은 넓게(Everyone 또는 Authenticated Users 변경 권한), **NTFS 권한으로 세밀하게** 관리
- 권한은 개인이 아니라 **그룹**에 준다 (사람이 바뀌어도 그룹만 조정)
- 네트워크 드라이브 연결: `net use Z: \\fs01\공유 /persistent:yes`

---

## 7. 이벤트 뷰어 — 윈도우 장애 분석의 출발점

`eventvwr.msc` → **Windows 로그**

| 로그 | 내용 |
|---|---|
| **시스템(System)** | 드라이버·서비스·하드웨어, 예기치 않은 종료 |
| **응용 프로그램(Application)** | 프로그램(SQL Server, IIS 등) 오류 |
| **보안(Security)** | 로그인 성공/실패, 권한 사용 (감사) |
| 설치(Setup) | 업데이트·역할 설치 |

수준: **위험(Critical)**, **오류(Error)**, 경고(Warning), 정보(Information)

### 외워 두면 좋은 이벤트 ID

| ID | 로그 | 의미 |
|---|---|---|
| **41** | 시스템 (Kernel-Power) | 정상 종료 없이 재부팅됨 (전원 차단, 강제 종료, 블루스크린) |
| **6008** | 시스템 | 이전 시스템 종료가 예기치 않았음 |
| 1074 | 시스템 | 누가/어떤 프로그램이 재부팅을 시작했는지 |
| 7034 / 7031 | 시스템 | 서비스가 예기치 않게 종료됨 |
| **4624 / 4625** | 보안 | 로그온 **성공 / 실패** |
| 4740 | 보안 (DC) | 계정 잠김 |

> 필터: 오른쪽 "현재 로그 필터링"에서 이벤트 ID·수준·시간으로 걸러 보세요.

---

## 8. 원격 데스크톱(RDP)

- 활성화: `sysdm.cpl` → 원격 탭 → "이 컴퓨터에 대한 원격 연결 허용", 방화벽에서 3389 허용
- 접속: `mstsc` 실행 → 서버 IP 입력
- 기본적으로 관리용 동시 접속 **2세션**까지 (더 많은 사용자는 RDS 역할 + 라이선스 필요)
- 보안: NLA(네트워크 수준 인증) 사용, 인터넷에 3389를 직접 열지 않는다(VPN 경유)

---

## 9. 현장 명령어 모음

### cmd

| 명령어 | 용도 |
|---|---|
| `ipconfig /all` | IP·MAC·DNS·DHCP 정보 |
| `ipconfig /release` / `/renew` / `/flushdns` | DHCP 다시 받기, DNS 캐시 비우기 |
| `ping`, `tracert`, `nslookup`, `pathping` | 연결·경로·DNS 확인 |
| `netstat -ano` | 연결·Listen 포트와 PID |
| `hostname`, `whoami`, `systeminfo` | 이름, 현재 사용자, OS·업데이트·가동 시간 정보 |
| `sfc /scannow` | 손상된 시스템 파일 검사·복구 |
| `DISM /Online /Cleanup-Image /RestoreHealth` | 윈도우 이미지 복구 (sfc가 실패할 때) |
| `chkdsk C: /f` | 디스크 파일시스템 검사 |
| `shutdown /r /t 0` | 즉시 재부팅 |
| `gpupdate /force`, `gpresult /r` | 그룹 정책 적용·확인 |
| `net user`, `net localgroup administrators` | 로컬 사용자·관리자 그룹 확인 |

### PowerShell (윈도우 관리의 표준)

PowerShell 명령은 **`동사-명사`** 형태라 이름으로 뜻을 짐작할 수 있습니다.

```powershell
Get-Service                                   # 서비스 목록
Get-Service -Name Spooler | Restart-Service   # 인쇄 스풀러 재시작
Get-Process | Sort-Object CPU -Descending | Select-Object -First 5   # CPU 많이 쓰는 프로세스 5개
Get-NetIPAddress -AddressFamily IPv4          # IP 확인
Get-NetAdapter                                # NIC 상태·속도
New-NetIPAddress -InterfaceAlias "Ethernet" -IPAddress 192.168.10.30 -PrefixLength 24 -DefaultGateway 192.168.10.1
Set-DnsClientServerAddress -InterfaceAlias "Ethernet" -ServerAddresses 192.168.10.5
Test-NetConnection 192.168.10.5 -Port 445     # 특정 포트 연결 확인 (ping + 포트)
Get-WinEvent -LogName System -MaxEvents 20    # 최근 시스템 로그 20개
Get-Volume                                    # 디스크 용량
Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 5   # 최근 업데이트
Get-Help Get-Service -Examples                # 도움말과 예제
```

---

## 10. 업데이트와 백업

- **Windows Update / WSUS**: 매월 둘째 주 화요일(미국 시간) 보안 업데이트(Patch Tuesday). 기업은 WSUS 등으로 승인 후 배포.
- 업데이트 후 재부팅이 필요한 경우가 많으므로 **작업 시간과 재부팅을 고객과 미리 협의**한다.
- **Windows Server 백업**(기능), **볼륨 섀도 복사본(VSS)**: 파일 이전 버전 복원
- **Hyper-V**: 윈도우 서버의 가상화 역할. 체크포인트(스냅샷)는 백업을 대신하지 못한다.

---

## 이 저장소에서 찾아보기

이 저장소는 리눅스 기반이지만, 비교해 보면 개념이 같습니다.

| 이 저장소 (리눅스/Docker) | 윈도우 서버에서는 |
|---|---|
| `docker compose logs`, journalctl | 이벤트 뷰어 |
| Grafana 대시보드 | 성능 모니터, Windows Admin Center |
| Nginx 로드밸런서 | IIS + ARR, 또는 NLB(네트워크 부하 분산) 기능 |

## 한 줄 요약

> 윈도우 서버는 **역할(서비스 제공)과 기능(부가)** 을 추가해 쓰고, **AD**로 사용자·PC를 중앙 관리한다
> (AD는 **DNS와 시간 동기화**가 생명). 장애 분석은 **이벤트 뷰어(41, 6008, 4625)**, 원격은 **RDP 3389**,
> 관리는 **PowerShell(동사-명사)**. 공유 폴더 권한은 **공유·NTFS 중 더 제한적인 쪽**이 적용된다.
