# 15. 모니터링: 실습과제

> **상황:** 어젯밤 앱 한 대가 죽었는데 아침까지 아무도 몰랐습니다. 다음에는 30초 안에 알아야 합니다.
> **준비:** 14단계까지의 서비스가 켜져 있어야 합니다. 이 저장소의 `infra/`를 켜 두었다면 9090번이 겹치니 끄세요.

## 과제 1. Prometheus와 Grafana 켜기

`hello-ops`에 아래 파일을 만들고 켜세요.

| 파일 | 내용 |
|---|---|
| `monitoring/prometheus.yml` | `hello-ops`라는 job으로 app1~3의 8000번을 5초마다 수집 |
| `monitoring/alerts.yml` | 알림 규칙 (과제 3) |
| `monitoring/grafana-datasource.yml` | Grafana가 켜질 때 Prometheus를 자동 연결 |
| `compose.monitoring.yml` | `prom/prometheus:v3.17.0`(9090번), `grafana/grafana:13.4.1`(3000번) |

포트는 **내 PC에서만** 열리게 `127.0.0.1:9090:9090`처럼 적습니다. Grafana 비밀번호는 `.env`의 `GRAFANA_PASSWORD`를 씁니다.

확인: `http://localhost:9090/targets`에서 세 앱이 모두 `UP`

## 과제 2. 질문하고 그래프 그리기

1. `~/ops-lab/15/queries.txt`에 PromQL을 적으세요. 채점기가 실제로 실행해 봅니다.
   ```text
   alive=살아 있는 hello-ops 앱의 개수
   traffic=1초에 들어오는 전체 요청 수
   by_path=주소(path)별 초당 요청 수
   ```
2. `http://localhost:3000`에 로그인(admin)해 위 세 질의로 그래프 세 개짜리 대시보드를 만드세요. (자동 채점 안 됨)

## 과제 3. 알림 규칙

| 이름 | 조건 | 기다림 |
|---|---|---|
| `InstanceDown` | hello-ops 앱 하나가 수집되지 않는다 | 15초 |
| `HighErrorRate` | `/`의 5xx 비율이 5%를 넘는다 | 30초 |

각 규칙에 "무슨 일이고 무엇을 보면 되는지"를 `annotations`에 적으세요.

## 과제 4. 울려 보기

1. `app2`를 끄고 `http://localhost:9090/alerts`에서 pending → firing으로 바뀌는 것을 본다.
2. 울린 상태를 저장한다: `curl -s http://localhost:9090/api/v1/alerts > ~/ops-lab/15/alert.json`
3. app2를 다시 켜고 알림이 사라지는지 본다.

## 과제 5. 커밋

## 도전 과제 (선택). 메신저로 받기

Alertmanager를 추가해 Discord로 알림을 받아 보세요. 설정 예시는 정답 맨 아래에 있습니다.

## 자동 채점

app2를 다시 켠 뒤 채점하세요.

```text
bash ~/course/docs/bootcamp/check.sh 15
```

## 확인 문제

1. 지표와 로그는 각각 언제 쓰나요?
2. `http_requests_total`을 그대로 그리지 않고 `rate()`를 쓰는 이유는?
3. "CPU 80% 넘으면 새벽에도 전화"라는 알림은 좋은 알림일까요?
4. Prometheus 자체가 죽으면 어떻게 알 수 있을까요?
5. `for: 15s`를 없애면 어떤 일이 생길까요?

---
---

# 정답

## 과제 1과 3

```bash
cd ~/ops-lab/hello-ops
mkdir -p monitoring ~/ops-lab/15
cat > monitoring/prometheus.yml <<'EOF'
global:
  scrape_interval: 5s
  evaluation_interval: 5s

rule_files:
  - /etc/prometheus/alerts.yml

scrape_configs:
  - job_name: hello-ops
    static_configs:
      - targets: ["app1:8000", "app2:8000", "app3:8000"]
EOF
cat > monitoring/alerts.yml <<'EOF'
groups:
  - name: hello-ops
    rules:
      - alert: InstanceDown
        expr: up{job="hello-ops"} == 0
        for: 15s
        labels:
          severity: warning
        annotations:
          summary: "{{ $labels.instance }} 가 응답하지 않습니다"
          action: "docker compose ps 로 상태를 보고 docker compose logs 로 원인을 찾으세요"

      - alert: HighErrorRate
        expr: |
          sum(rate(http_requests_total{path="/",status=~"5.."}[1m]))
            / sum(rate(http_requests_total{path="/"}[1m])) > 0.05
        for: 30s
        labels:
          severity: critical
        annotations:
          summary: "첫 화면의 오류 비율이 5%를 넘었습니다"
          action: "런북의 '503이 나올 때'를 따라 DB부터 확인하세요"
EOF
cat > monitoring/grafana-datasource.yml <<'EOF'
apiVersion: 1
datasources:
  - name: Prometheus
    type: prometheus
    url: http://prometheus:9090
    isDefault: true
EOF
cat > compose.monitoring.yml <<'EOF'
services:
  prometheus:
    image: prom/prometheus:v3.17.0
    ports:
      - "127.0.0.1:9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - ./monitoring/alerts.yml:/etc/prometheus/alerts.yml:ro
      - prometheus_data:/prometheus
    restart: unless-stopped

  grafana:
    image: grafana/grafana:13.4.1
    ports:
      - "127.0.0.1:3000:3000"
    environment:
      GF_SECURITY_ADMIN_PASSWORD: ${GRAFANA_PASSWORD:?.env에 GRAFANA_PASSWORD를 적으세요}
    volumes:
      - ./monitoring/grafana-datasource.yml:/etc/grafana/provisioning/datasources/prometheus.yml:ro
      - grafana_data:/var/lib/grafana
    restart: unless-stopped

volumes:
  prometheus_data:
  grafana_data:
EOF
cat >> .env <<'EOF'
COMPOSE_FILE=compose.yml:compose.monitoring.yml
GRAFANA_PASSWORD=change-me-too
EOF
cat >> .env.example <<'EOF'
COMPOSE_FILE=compose.yml:compose.monitoring.yml
GRAFANA_PASSWORD=여기에_비밀번호를_정해서_적으세요
EOF
docker compose up -d
sleep 15
docker compose exec -T prometheus promtool check config /etc/prometheus/prometheus.yml
curl -s http://localhost:9090/api/v1/targets | grep -o '"health":"[a-z]*"'
```

> 13단계 CI의 Compose 검사는 `compose.yml`만 보므로 그대로 통과합니다. CI에는 `.env`가 없어 `COMPOSE_FILE`도 없기 때문입니다.
> 모니터링 파일까지 검사하려면 `docker compose -f compose.yml -f compose.monitoring.yml config -q`를 추가하고 `GRAFANA_PASSWORD`도 임시 값으로 주세요.

## 과제 2

```bash
cat > ~/ops-lab/15/queries.txt <<'EOF'
alive=sum(up{job="hello-ops"})
traffic=sum(rate(http_requests_total[1m]))
by_path=sum by (path) (rate(http_requests_total[1m]))
EOF
```

`alive`는 `count(up{job="hello-ops"} == 1)`도 맞습니다. 차이는 모두 죽었을 때 `sum`은 0, `count`는 "결과 없음"이라는 점입니다.

Grafana: 왼쪽 메뉴 **Dashboards → New → New dashboard**에서 그래프를 추가하고, 데이터 소스로 Prometheus를 고른 뒤 질의 칸을 **Code**로 바꿔 붙여 넣습니다. 버전에 따라 버튼 이름은 조금 다를 수 있습니다.

## 과제 4

```bash
docker compose stop app2
sleep 35
curl -s http://localhost:9090/api/v1/alerts > ~/ops-lab/15/alert.json
grep -o '"state":"[a-z]*"' ~/ops-lab/15/alert.json
docker compose start app2
sleep 12
curl -s http://localhost:9090/api/v1/alerts
```

이때 `curl http://localhost:8080/`은 계속 성공합니다. 사용자는 모르지만 우리는 압니다. 이것이 모니터링의 가치입니다.

## 과제 5

```bash
git add monitoring compose.monitoring.yml .env.example
git status --short
git commit -m "feat: Prometheus, Grafana, 알림 규칙 추가"
```

## 도전 과제

1. Discord 채널의 **채널 편집 → 연동 → 웹후크**에서 웹후크 URL을 만듭니다. 이 URL은 **비밀번호와 같습니다.** 커밋하지 마세요.
2. `monitoring/discord-webhook.txt`에 URL만 저장하고 `.gitignore`에 추가합니다.
3. `monitoring/alertmanager.yml`:
   ```yaml
   route:
     receiver: discord
     group_wait: 10s
     repeat_interval: 4h
   receivers:
     - name: discord
       discord_configs:
         - webhook_url_file: /etc/alertmanager/discord-webhook.txt
   ```
4. `compose.monitoring.yml`의 `services:` 아래에 추가:
   ```yaml
     alertmanager:
       image: prom/alertmanager:v0.35.1
       volumes:
         - ./monitoring/alertmanager.yml:/etc/alertmanager/alertmanager.yml:ro
         - ./monitoring/discord-webhook.txt:/etc/alertmanager/discord-webhook.txt:ro
       restart: unless-stopped
   ```
5. `monitoring/prometheus.yml`에 추가하고 `docker compose up -d` 후 `docker compose restart prometheus`:
   ```yaml
   alerting:
     alertmanagers:
       - static_configs:
           - targets: ["alertmanager:9093"]
   ```

## 확인 문제

1. 지표는 "이상이 있는지, 언제부터인지"를 빨리 알아챌 때, 로그는 "정확히 무엇이 왜 일어났는지"를 찾을 때 씁니다.
2. counter는 계속 늘기만 해서 그래프가 늘 올라가는 선이 됩니다. 속도로 바꿔야 평소와 다른지 보입니다. `rate()`는 앱이 다시 켜져 0이 된 것도 알아서 처리합니다.
3. 대개 아닙니다. CPU가 높아도 사용자가 불편하지 않을 수 있습니다. 새벽 전화는 오류 비율이나 지연 시간 같은 증상에 걸고, CPU는 낮에 볼 그래프나 덜 급한 알림으로 둡니다.
4. 같은 Prometheus로는 알 수 없습니다. 바깥의 다른 도구가 정기적으로 확인하거나, 항상 울리는 알림을 보내 두고 **끊기면** 이상으로 보는 방법(데드맨 스위치)을 씁니다.
5. 배포하며 잠깐 끊기는 순간에도 매번 울립니다. 알림 피로가 쌓입니다.

➡️ 다음: [16. Terraform](../16-terraform/study.md)
