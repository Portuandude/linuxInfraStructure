# 08. 웹 서버: 실습과제

> **상황:** `hello-ops`를 처음으로 세상에 내놓습니다. 사용자는 8080번 하나만 알면 됩니다.

## 과제 1. 앱을 손으로 배포하기

1. `hello-ops/app/app.py`를 `/opt/hello-ops/`로 복사한다.
2. systemd 서비스 `hello-ops`를 만든다. `www-data` 계정, 포트 8000, 버전(`APP_VERSION`)은 `0.0.1`, 죽으면 다시 켜지고, 부팅 때도 켜진다.

<details><summary>힌트</summary>

서비스 파일에서 환경변수는 `Environment=이름=값`으로 적습니다. 여러 줄 써도 됩니다.
</details>

## 과제 2. Nginx 앞에 세우기

8080번 포트에서 다음처럼 동작하게 하세요.

| 주소 | 결과 |
|---|---|
| `http://localhost:8080/` | `/var/www/hello-ops/index.html` (안에 `hello-ops`라는 글자) |
| `http://localhost:8080/api/health` | 앱의 `/health` 응답 |
| `http://localhost:8080/api/version` | 앱의 `/version` 응답 |

## 과제 3. 502 만들고 기록하기

1. 앱 서비스를 끄고 `curl -I http://localhost:8080/api/health`의 결과를 본다.
2. Nginx의 error.log에서 원인 문장을 찾아 `~/ops-lab/08/502.txt`에 저장한다.
3. 앱을 다시 켠다.

## 과제 4. 점검 안내 페이지

앱이 꺼졌을 때 사용자가 `502 Bad Gateway` 대신 **"점검 중입니다"** 라는 글을 보게 하세요. 결과 코드는 5xx로 남아야 합니다.

<details><summary>힌트</summary>

`error_page 502 503 504 /maintenance.html;`과 그 파일을 주는 `location`이 필요합니다.
</details>

## 과제 5. 설정도 코드다

Nginx 설정과 systemd 파일을 `hello-ops/deploy/` 폴더에 `nginx-host.conf`, `hello-ops.service`로 복사해 커밋하세요.
런북에 "502가 나면 확인할 것"도 추가합니다.

## 자동 채점

```text
bash ~/course/docs/bootcamp/check.sh 8
```

## 확인 문제

1. 앱이 직접 답할 수 있는데 Nginx를 앞에 두는 이유 두 가지는?
2. `nginx -t`를 안 하고 바로 재시작하면 어떤 일이 생길 수 있나요?
3. `reload`와 `restart`의 차이는?
4. 502와 504는 어떻게 다른가요?
5. 이번에 손으로 한 배포를 서버 10대에 해야 한다면 무엇이 힘들까요?

---
---

# 정답

## 과제 1

```bash
sudo mkdir -p /opt/hello-ops
sudo cp ~/ops-lab/hello-ops/app/app.py /opt/hello-ops/
sudo tee /etc/systemd/system/hello-ops.service <<'EOF'
[Unit]
Description=hello-ops app
After=network.target

[Service]
User=www-data
WorkingDirectory=/opt/hello-ops
Environment=PORT=8000
Environment=APP_VERSION=0.0.1
ExecStart=/usr/bin/python3 app.py
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now hello-ops
sleep 1
curl http://localhost:8000/version
```

## 과제 2와 4

점검 페이지까지 넣은 완성본입니다.

```bash
sudo mkdir -p /var/www/hello-ops
echo '<meta charset="utf-8"><h1>hello-ops</h1>' | sudo tee /var/www/hello-ops/index.html
echo '<meta charset="utf-8"><h1>점검 중입니다</h1>' | sudo tee /var/www/hello-ops/maintenance.html
sudo tee /etc/nginx/sites-available/hello-ops <<'EOF'
server {
    listen 8080;
    root /var/www/hello-ops;

    error_page 502 503 504 /maintenance.html;

    location / {
        index index.html;
    }

    location = /maintenance.html {
        internal;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
EOF
sudo ln -sf /etc/nginx/sites-available/hello-ops /etc/nginx/sites-enabled/hello-ops
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx
curl http://localhost:8080/
curl http://localhost:8080/api/health
curl http://localhost:8080/api/version
```

`internal`은 사용자가 주소로 직접 열 수 없고 Nginx가 내부에서만 쓰는 페이지라는 뜻입니다.

## 과제 3

```bash
mkdir -p ~/ops-lab/08
sudo systemctl stop hello-ops
curl -i http://localhost:8080/api/health
sudo grep "connect() failed" /var/log/nginx/error.log | tail -n 1 > ~/ops-lab/08/502.txt
cat ~/ops-lab/08/502.txt
sudo systemctl start hello-ops
sleep 1
curl http://localhost:8080/api/health
```

`Connection refused`가 핵심입니다. 5단계에서 배운 대로 "컴퓨터까지는 갔는데 그 포트에 아무도 없다"는 뜻이고, 여기서는 8000번의 앱이 꺼진 것입니다.

## 과제 5

```bash
cd ~/ops-lab/hello-ops
mkdir -p deploy
cp /etc/nginx/sites-available/hello-ops deploy/nginx-host.conf
cp /etc/systemd/system/hello-ops.service deploy/hello-ops.service
cat >> docs/runbook.md <<'EOF'

## 502가 나올 때
1. `systemctl status hello-ops`로 앱이 켜져 있는지 본다.
2. `/var/log/nginx/error.log`의 마지막 줄을 본다. `Connection refused`면 앱이 꺼진 것이다.
3. `journalctl -u hello-ops -n 50`에서 앱이 꺼진 이유를 찾는다.
EOF
git add deploy docs
git commit -m "feat: 서버 배포 설정과 502 런북 추가"
```

## 확인 문제

1. 정적 파일 제공, HTTPS와 접속 기록을 한곳에서 처리, 여러 앱으로 나눠 주기, 앱을 밖에 직접 드러내지 않기 등입니다.
2. 설정에 오타가 있으면 Nginx가 꺼진 뒤 다시 켜지지 못해 **전체 서비스가 멈춥니다.**
3. `reload`는 켜진 채로 새 설정만 읽어 접속이 끊기지 않습니다. `restart`는 완전히 껐다 켭니다.
4. 502는 뒤의 앱에서 제대로 된 답을 받지 못한 것(꺼짐 등), 504는 기다리다가 시간이 다 된 것(느림)입니다.
5. 서버마다 파이썬 버전과 설정이 조금씩 달라지고, 순서를 빠뜨리고, 누가 무엇을 했는지 모르게 됩니다. 이 고통을 Docker(9~12단계)와 CI/CD(13~14단계)가 해결합니다.

➡️ 다음: [09. Docker 기초](../09-docker-basic/study.md)
