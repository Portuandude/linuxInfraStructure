# 07. 윈도우 서버 기초 — 문제집

> 먼저 답을 적고 나서 `▶ 정답과 해설` 을 열어 보세요. 학습 문서: [study.md](study.md)

## A. 객관식

**1.** 윈도우 원격 데스크톱(RDP)의 기본 포트는?

① 22 ② 445 ③ 3389 ④ 5985

<details><summary>▶ 정답과 해설</summary>

**정답: ③** 22는 SSH, 445는 SMB 파일 공유, 5985는 PowerShell 원격(WinRM HTTP).
</details>

**2.** 사용자·컴퓨터 계정을 중앙에서 관리하고 로그인 인증을 처리하는 서버는?

① 파일 서버 ② 도메인 컨트롤러 ③ DHCP 서버 ④ 웹 서버

<details><summary>▶ 정답과 해설</summary>

**정답: ②** 도메인 컨트롤러(DC). AD DS 역할을 설치하고 승격하면 DC가 된다.
</details>

**3.** 그룹 정책(GPO)을 즉시 다시 적용하는 명령어는?

① gpresult /r ② gpupdate /force ③ ipconfig /renew ④ sfc /scannow

<details><summary>▶ 정답과 해설</summary>

**정답: ②** gpresult /r은 적용된 정책을 **확인**하는 명령어.
</details>

**4.** 다음 중 서버의 "역할(Role)"이 아니라 "기능(Feature)"에 해당하는 것은?

① DNS 서버 ② DHCP 서버 ③ Active Directory 도메인 서비스 ④ 장애 조치(Failover) 클러스터링

<details><summary>▶ 정답과 해설</summary>

**정답: ④** 장애 조치 클러스터링은 서버를 돕는 **기능**이다. ①②③은 다른 컴퓨터에 서비스를 제공하는 **역할**.
</details>

**5.** DHCP 서버에서 프린터(특정 MAC 주소)에 항상 같은 IP를 주도록 하는 설정은?

① 제외 범위 ② 예약 ③ 임대 기간 ④ 전달자

<details><summary>▶ 정답과 해설</summary>

**정답: ②** 예약(Reservation). 제외 범위는 아예 나눠 주지 않을 주소, 전달자(Forwarder)는 DNS 서버 설정.
</details>

**6.** 이벤트 뷰어 **보안** 로그에서 "로그온 실패"를 나타내는 이벤트 ID는?

① 41 ② 4624 ③ 4625 ④ 6008

<details><summary>▶ 정답과 해설</summary>

**정답: ③** 4625 = 로그온 실패, 4624 = 로그온 성공. 41(Kernel-Power)·6008은 시스템 로그의 비정상 종료 관련 이벤트.
</details>

## B. 단답형

**7.** 사용자가 `\\fs01\영업` 공유 폴더에 접근한다. 공유 권한은 "모든 사용자: 읽기", NTFS 권한은 "영업팀: 수정"이다. 영업팀 직원이 네트워크로 접근할 때 실제 권한은?

<details><summary>▶ 정답과 해설</summary>

**정답: 읽기**

네트워크로 접근하면 공유 권한과 NTFS 권한 중 **더 제한적인 쪽**이 적용된다. 읽기 < 수정 → **읽기**.
그래서 실무에서는 공유 권한을 넓게(예: Authenticated Users 변경) 두고 NTFS 권한으로 세밀하게 관리한다.
</details>

**8.** PowerShell로 192.168.10.5 서버의 445번 포트가 열려 있는지 확인하는 명령어를 쓰시오.

<details><summary>▶ 정답과 해설</summary>

`Test-NetConnection 192.168.10.5 -Port 445`

결과의 `TcpTestSucceeded : True` 면 열려 있다.
</details>

**9.** PowerShell로 "Spooler" 서비스의 상태를 확인하고 재시작하는 명령어를 쓰시오.

<details><summary>▶ 정답과 해설</summary>

```powershell
Get-Service -Name Spooler
Restart-Service -Name Spooler
```

(GUI라면 `services.msc` → Print Spooler → 다시 시작)
</details>

**10.** 손상된 윈도우 시스템 파일을 검사·복구하는 명령어 두 가지를 실행 순서대로 쓰시오.

<details><summary>▶ 정답과 해설</summary>

1. `sfc /scannow`
2. sfc가 복구하지 못하면 `DISM /Online /Cleanup-Image /RestoreHealth` 로 윈도우 이미지 자체를 복구한 뒤 다시 `sfc /scannow`

(관리자 권한 명령 프롬프트에서 실행)
</details>

## C. 현장 상황형

**11.** 새 PC를 도메인(`corp.example.com`)에 가입하려는데 "도메인 컨트롤러에 연결할 수 없습니다" 오류가 난다. PC의 IP 설정은 IP 192.168.10.77, 게이트웨이 192.168.10.1, **DNS 8.8.8.8** 이다. 원인과 조치는?

<details><summary>▶ 정답과 해설</summary>

**원인:** AD는 DNS로 도메인 컨트롤러를 찾는다(SRV 레코드). PC의 DNS가 **외부 DNS(8.8.8.8)** 로 되어 있으면 사내 도메인 `corp.example.com` 의 DC를 찾을 수 없다.

**조치:** PC의 DNS 서버를 **사내 DNS(보통 DC의 IP)** 로 변경 → `nslookup corp.example.com` 으로 확인 → 다시 도메인 가입.
DHCP를 쓰는 환경이라면 DHCP 범위 옵션 006(DNS 서버)이 DC를 가리키는지도 확인한다.
</details>

**12.** 고객이 "서버가 밤사이 혼자 재부팅된 것 같다"고 한다. 원인을 찾기 위해 이벤트 뷰어에서 무엇을 볼 것인가?

<details><summary>▶ 정답과 해설</summary>

**시스템 로그**에서 해당 시간대를 필터링해서 다음을 확인한다.

- **1074**: 누가/어떤 프로세스가 재부팅을 시작했는지 (예: Windows Update 자동 재부팅, 관리자 작업)
- **41 (Kernel-Power)**, **6008**: 정상 종료 없이 꺼짐 → 전원 문제, 블루스크린, 하드웨어 문제 의심
- 블루스크린이었다면 BugCheck(1001) 이벤트와 덤프 파일(`C:\Windows\MEMORY.DMP` 또는 Minidump)
- 업데이트 이력: `Get-HotFix`, 설치(Setup) 로그
- 하드웨어 원인 의심 시 **BMC(iDRAC/iLO)의 SEL 로그**에서 전원·온도·메모리 오류도 함께 확인 (01장)
</details>

**13.** 아침 9시에 여러 직원이 "인터넷은 되는데 공유 폴더·사내 시스템 로그인이 안 된다"고 한다. 시간 동기화와 관련해 확인할 것은?

<details><summary>▶ 정답과 해설</summary>

AD 인증(Kerberos)은 PC와 DC의 시간이 **5분 이상** 어긋나면 실패한다.

- PC와 DC의 시간 비교, `w32tm /query /status` 로 시간 원본(Source) 확인
- DC(특히 PDC 에뮬레이터 역할 DC)가 신뢰할 수 있는 외부 NTP 서버와 동기화되는지 확인
- 시간 차가 원인이라면 `w32tm /resync` 로 재동기화

(그 외 함께 볼 것: DC 서버 자체 상태, 계정 잠김 이벤트 4740, DNS)
</details>

**14.** 직원 10명이 새로 입사했다. 이들이 "영업" 공유 폴더를 쓰게 하려면 권한을 어떻게 주는 것이 좋은가? 이유도 쓰시오.

<details><summary>▶ 정답과 해설</summary>

**모범 답안:** 개인 계정에 직접 권한을 주지 않고, AD의 **"영업팀" 보안 그룹**에 NTFS 권한을 준 뒤 신규 직원 계정을 그 그룹에 추가한다.

**이유:** 사람이 들어오고 나갈 때 그룹 구성원만 바꾸면 되므로 관리가 쉽고, 권한 누락·과다 부여 실수가 줄며, "누가 어떤 권한을 가졌는지" 감사(점검)하기도 쉽다.
</details>

**15.** 신규 서버를 설치했는데 장치 관리자에서 네트워크 어댑터에 노란 느낌표가 있고 네트워크가 안 된다. 어떻게 해결하는가?

<details><summary>▶ 정답과 해설</summary>

**원인:** NIC **드라이버가 설치되지 않음**(윈도우 기본 드라이버에 없는 서버용 NIC).

**해결:**
1. 장치 속성에서 하드웨어 ID 확인 → 정확한 모델 파악
2. 다른 PC에서 **서버 제조사 지원 사이트**(또는 Dell Lifecycle Controller, HPE SPP 같은 제조사 도구)에서 드라이버를 받아 USB나 BMC 가상 미디어로 전달
3. 설치 후 링크 상태·속도(`Get-NetAdapter`) 확인, IP 설정

현장 팁: 출동 전에 **서버 모델에 맞는 드라이버·펌웨어 패키지를 USB에 미리 준비**해 두면 시간을 크게 줄일 수 있다.
</details>
