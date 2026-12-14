# 03. 네트워크 기초 — 문제집

> 먼저 답을 적고 나서 `▶ 정답과 해설` 을 열어 보세요. 학습 문서: [study.md](study.md)

## A. 객관식

**1.** OSI 7계층을 아래(1계층)부터 순서대로 바르게 나열한 것은?

① 물리 – 네트워크 – 데이터링크 – 전송 – 세션 – 표현 – 응용
② 물리 – 데이터링크 – 네트워크 – 전송 – 세션 – 표현 – 응용
③ 물리 – 데이터링크 – 전송 – 네트워크 – 표현 – 세션 – 응용
④ 데이터링크 – 물리 – 네트워크 – 전송 – 세션 – 표현 – 응용

<details><summary>▶ 정답과 해설</summary>

**정답: ②** "물·데·네·전·세·표·응"
</details>

**2.** 라우터가 동작하는 OSI 계층과, 그 계층에서 사용하는 주소의 짝으로 옳은 것은?

① 2계층 – MAC 주소 ② 3계층 – IP 주소 ③ 4계층 – 포트 번호 ④ 7계층 – 도메인

<details><summary>▶ 정답과 해설</summary>

**정답: ②** 라우터는 3계층(네트워크) 장비로 IP 주소를 보고 경로를 결정한다. 스위치는 2계층(MAC 주소).
</details>

**3.** 전송 계층(4계층)의 데이터 단위(PDU)는?

① 비트 ② 프레임 ③ 패킷 ④ 세그먼트

<details><summary>▶ 정답과 해설</summary>

**정답: ④** 1계층 비트, 2계층 프레임, 3계층 패킷, 4계층 세그먼트(UDP는 데이터그램이라고도 함).
</details>

**4.** 다음 중 UDP를 주로 사용하는 서비스는?

① SSH ② HTTP ③ DHCP ④ FTP

<details><summary>▶ 정답과 해설</summary>

**정답: ③** DHCP는 UDP 67(서버)/68(클라이언트)을 쓴다. 나머지는 TCP.
</details>

**5.** TCP 3-way 핸드셰이크의 순서로 옳은 것은?

① SYN → ACK → SYN+ACK ② SYN → SYN+ACK → ACK ③ ACK → SYN → FIN ④ SYN → FIN → ACK

<details><summary>▶ 정답과 해설</summary>

**정답: ②**
</details>

**6.** IP 주소를 알고 있을 때 같은 네트워크에 있는 장비의 MAC 주소를 알아내는 프로토콜은?

① DNS ② DHCP ③ ARP ④ ICMP

<details><summary>▶ 정답과 해설</summary>

**정답: ③** ARP(Address Resolution Protocol). 브로드캐스트로 물어보고 해당 장비가 유니캐스트로 답한다.
</details>

**7.** DHCP 동작 4단계(DORA)의 순서로 옳은 것은?

① Discover – Offer – Request – Ack
② Discover – Request – Offer – Ack
③ Request – Offer – Discover – Ack
④ Offer – Discover – Request – Ack

<details><summary>▶ 정답과 해설</summary>

**정답: ①**
</details>

**8.** 도메인 이름을 IPv4 주소로 연결하는 DNS 레코드는?

① A ② AAAA ③ MX ④ PTR

<details><summary>▶ 정답과 해설</summary>

**정답: ①** AAAA는 IPv6, MX는 메일 서버, PTR은 IP → 도메인(역방향).
</details>

## B. 단답형 — 포트 번호

**9.** 다음 서비스의 기본 포트 번호를 쓰시오.

(a) SSH (b) DNS (c) HTTPS (d) RDP (e) HTTP (f) SMTP (g) SNMP (h) NTP

<details><summary>▶ 정답과 해설</summary>

(a) 22 (b) 53 (c) 443 (d) 3389 (e) 80 (f) 25 (g) 161 (Trap은 162) (h) 123
</details>

**10.** MAC 주소는 몇 비트이며, 앞쪽 24비트는 무엇을 나타내는가?

<details><summary>▶ 정답과 해설</summary>

**정답:** 48비트. 앞 24비트는 **제조사 식별 번호(OUI)**, 뒤 24비트는 제조사가 붙이는 일련번호.
</details>

**11.** 브로드캐스트 MAC 주소를 쓰시오.

<details><summary>▶ 정답과 해설</summary>

**정답:** `FF:FF:FF:FF:FF:FF` (48비트가 모두 1)
</details>

## C. 현장 상황형

**12.** 고객 PC의 `ipconfig` 결과 IPv4 주소가 `169.254.23.115` 로 나온다. 무슨 의미이며 무엇을 점검해야 하는가?

<details><summary>▶ 정답과 해설</summary>

**의미:** **DHCP 서버에서 IP를 받지 못해** 윈도우가 스스로 임시 주소(APIPA, 169.254.0.0/16)를 붙인 것. 이 주소로는 다른 네트워크(인터넷)와 통신할 수 없다.

**점검 순서(아래 계층부터):**
1. 랜 케이블 연결·링크 LED (1계층)
2. 스위치 포트 상태, 올바른 **VLAN** 에 속해 있는지 (2계층)
3. DHCP 서버 동작 여부, **주소 풀이 고갈**되지 않았는지
4. DHCP 서버가 다른 네트워크에 있다면 라우터의 **DHCP 릴레이(ip helper-address)** 설정
5. 조치 후 `ipconfig /release` → `ipconfig /renew` 로 다시 받기
</details>

**13.** 사용자가 "`ping 8.8.8.8` 은 되는데 `www.google.com` 으로는 인터넷이 안 된다"고 한다. 가장 의심되는 원인과 확인 방법은?

<details><summary>▶ 정답과 해설</summary>

**원인:** IP 통신(3계층)은 정상이므로 **DNS(이름 → IP 변환) 문제**가 가장 의심된다.

**확인 방법:**
- `ipconfig /all` 로 DNS 서버 주소가 올바른지 확인
- `nslookup www.google.com` 으로 조회가 되는지 확인
- 다른 DNS 서버로 조회해 보기: `nslookup www.google.com 8.8.8.8`
- `ipconfig /flushdns` 로 캐시 비우기, `hosts` 파일에 잘못된 항목이 있는지 확인
</details>

**14.** 서버에 `ping` 은 응답이 없는데, 웹 브라우저로 그 서버의 웹 페이지(443)는 잘 열린다. 왜 이런 일이 생길 수 있는가?

<details><summary>▶ 정답과 해설</summary>

**정답:** 서버나 중간 방화벽이 **ICMP(ping)를 차단**하도록 설정되어 있기 때문이다. ping 실패가 곧 "서버가 죽었다"는 뜻은 아니다.

이럴 때는 실제 서비스 포트로 확인한다: `Test-NetConnection 서버 -Port 443` (윈도우) 또는 `nc -zv 서버 443` (리눅스).
</details>

**15.** 웹 서버 접속 시 클라이언트가 보낸 SYN에 대해 서버가 RST로 응답했다. 어떤 상황으로 추정할 수 있는가?

<details><summary>▶ 정답과 해설</summary>

**정답:** 서버까지 **네트워크 경로는 정상**이지만, 해당 포트에서 **듣고(Listen) 있는 프로그램이 없다**(서비스가 꺼짐, 다른 포트에서 동작 중 등).

반대로 **아무 응답이 없고 타임아웃**이 난다면 중간 방화벽이 패킷을 버리고(Drop) 있거나 경로 문제일 가능성이 크다. → "거절(RST)"과 "무응답(timeout)"을 구분하는 것이 트러블슈팅의 중요한 단서.
</details>

**16.** 다음 장비·개념을 OSI 계층 번호와 연결하시오.

(a) 허브 (b) 스위치 (c) 라우터 (d) TCP (e) HTTP (f) 이더넷 프레임 (g) IP

<details><summary>▶ 정답과 해설</summary>

(a) 1 (b) 2 (c) 3 (d) 4 (e) 7 (f) 2 (g) 3

참고: L3 스위치는 라우팅 기능이 있는 스위치(3계층), L4/L7 스위치는 로드밸런서 같은 장비를 말한다.
</details>
