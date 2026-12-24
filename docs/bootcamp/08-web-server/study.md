# 08. 웹 서버: Nginx와 리버스 프록시

## 이번에 배울 것
- 앱을 서버에 "배포"한다는 것이 실제로 무엇인지
- Nginx로 페이지를 보여 주고, 앱 앞에 세우는 방법
- 502 오류를 만들고 고치는 방법

> 준비: 7단계에서 만든 `~/ops-lab/hello-ops` 저장소

---

## 1. 우리 앱을 만나기

`hello-ops/app/app.py`가 앞으로 운영할 앱입니다. 코드를 다 이해할 필요는 없습니다. 운영자는 네 가지를 먼저 묻습니다.

| 질문 | hello-ops의 답 |
|---|---|
| 몇 번 포트로 듣나 | `PORT` (기본 8000) |
| 살아 있는지 어디서 보나 | `GET /health` |
| 설정은 어떻게 바꾸나 | 환경변수 (`APP_VERSION`, `INSTANCE`, `DB_HOST` 등) |
| 로그는 어디에 남나 | 화면(표준 출력) |

**환경변수**는 프로그램을 켤 때 옆에 쥐여 주는 쪽지입니다. 코드를 고치지 않고 동작을 바꿀 수 있습니다.

```bash
cd ~/ops-lab/hello-ops/app
PORT=8000 APP_VERSION=test python3 app.py > /tmp/hello.log &
sleep 1
curl http://localhost:8000/
curl http://localhost:8000/health
curl http://localhost:8000/version
cat /tmp/hello.log
pkill -f "python3 app.py"
```

`/`를 부를 때마다 `visits`가 늘어납니다. 지금은 메모리에만 세므로 앱을 껐다 켜면 0부터 다시 셉니다. (11단계에서 고칩니다)

## 2. 배포란

**배포**는 "만든 프로그램을 실제로 쓰는 자리에 옮기고 켜는 일"입니다. 가장 원시적인 배포를 직접 해 보면
나중에 Docker와 CI/CD가 **무엇을 편하게 해 주는지** 알게 됩니다.

1. 파일을 서버의 자리(`/opt/hello-ops`)로 복사
2. 서비스로 등록하고 켜기 (4단계)
3. 확인

## 3. 웹 서버가 왜 또 필요한가

앱이 이미 HTTP로 답하는데 왜 앞에 Nginx를 세울까요?

```text
            ┌──────────── 서버 ─────────────┐
 사용자 ──▶ │ Nginx(8080) ──▶ 앱(8000)      │
            │     └──▶ 그림, HTML 파일       │
            └────────────────────────────────┘
```

식당의 **홀 매니저**와 같습니다. 손님은 매니저만 만나고, 매니저가 주방에 전달합니다.

- 이미지나 HTML 같은 **정적 파일**을 빠르게 준다
- HTTPS 처리, 접속 기록, 요청 제한을 한곳에서 한다
- 뒤의 앱이 여러 개여도 손님은 주소 하나만 알면 된다 (12단계)
- 앱을 밖에 직접 드러내지 않는다

이렇게 앞에서 대신 받아 뒤로 넘기는 것을 **리버스 프록시**라고 합니다.

## 4. Nginx 설치와 구조

```bash
sudo apt install -y nginx
nginx -v
ls /etc/nginx
```

| 위치 | 내용 |
|---|---|
| `/etc/nginx/nginx.conf` | 전체 설정 |
| `/etc/nginx/sites-available/` | 사이트별 설정을 두는 곳 |
| `/etc/nginx/sites-enabled/` | **실제로 켜진** 사이트. 위 폴더의 파일로 가는 바로가기를 둔다 |
| `/var/log/nginx/access.log` | 들어온 요청 기록 |
| `/var/log/nginx/error.log` | 오류 기록. **문제가 나면 여기부터** |

> 설치 직후 Nginx가 80번 포트에서 켜지지 못하면, 다른 프로그램(예: 이 저장소의 Docker 구성)이 80번을 쓰는 중일 수 있습니다.
> `sudo ss -tlnp | grep ':80 '`으로 확인하세요. 우리는 8080번을 쓰므로 기본 사이트를 끄면 해결됩니다.

## 5. 설정 읽기

연습으로 아주 작은 사이트를 8088번에 켜 봅니다.

```bash
sudo mkdir -p /var/www/demo
echo "<h1>demo page</h1>" | sudo tee /var/www/demo/index.html
sudo tee /etc/nginx/sites-available/demo <<'EOF'
server {
    listen 8088;

    location / {
        root /var/www/demo;
    }

    location /hello {
        return 200 "hi from nginx\n";
    }
}
EOF
sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -sf /etc/nginx/sites-available/demo /etc/nginx/sites-enabled/demo
sudo nginx -t                         # 문법 검사. 반드시 먼저!
sudo systemctl restart nginx
curl http://localhost:8088/
curl http://localhost:8088/hello
```

- `server { }`: 사이트 하나. `listen`은 듣는 포트입니다.
- `location 경로 { }`: 그 경로로 시작하는 요청을 어떻게 처리할지 정합니다.
- 문장 끝마다 `;`가 필요합니다. 빠뜨리는 실수가 가장 흔합니다.

설정을 고칠 때의 순서는 항상 **① 고치기 → ② `sudo nginx -t` → ③ `sudo systemctl reload nginx`** 입니다.
`reload`는 접속을 끊지 않고 새 설정만 읽습니다.

## 6. 앱으로 넘기기

```text
location /api/ {
    proxy_pass http://127.0.0.1:8000/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

- `proxy_pass`: 요청을 넘길 곳
- **끝의 `/`가 중요합니다.** 있으면 `/api/health`가 앱에 `/health`로 전달되고, 없으면 `/api/health` 그대로 전달됩니다.
- `proxy_set_header`: 앱 눈에는 모든 요청이 Nginx에서 온 것처럼 보이므로 진짜 손님 정보를 쪽지에 적어 줍니다.

## 7. 5xx 오류 읽기

| 코드 | Nginx error.log의 글 | 뜻 | 할 일 |
|---|---|---|---|
| 502 | `connect() failed (111: Connection refused)` | 뒤의 앱이 꺼져 있음 | 앱 상태와 로그 확인 |
| 502 | `host not found in upstream` | 넘길 곳의 이름을 못 찾음 | 이름, 앱 켜짐 확인 |
| 504 | `upstream timed out` | 앱이 너무 느림 | 앱, DB가 느린 이유 찾기 |
| 403 | `Permission denied` | Nginx가 파일을 못 읽음 | 파일과 상위 폴더 권한 (3단계) |

연습 사이트를 정리합니다.

```bash
sudo rm /etc/nginx/sites-enabled/demo /etc/nginx/sites-available/demo
sudo rm -r /var/www/demo
sudo systemctl reload nginx
```

---

## 한 줄 요약
Nginx는 앱 앞에 선 매니저다. 502는 매니저는 멀쩡한데 주방이 대답하지 않는다는 뜻이다.

➡️ [실습과제](lab.md)
