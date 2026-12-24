"""hello-ops: 이 과정 내내 운영할 작은 웹 서비스.

운영자는 코드를 몰라도 아래 네 가지는 꼭 알아야 합니다.
  1. 어느 포트로 듣는가      -> PORT (기본 8000)
  2. 살아 있는지 어디서 보나  -> GET /health
  3. 설정은 어떻게 바꾸나     -> 환경변수 (아래 os.environ 부분)
  4. 로그는 어디에 남나       -> 화면(표준 출력)
"""
import json
import os
import signal
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8000"))
VERSION = os.environ.get("APP_VERSION", "dev")
INSTANCE = os.environ.get("INSTANCE", socket.gethostname())
DB_HOST = os.environ.get("DB_HOST", "")
BROKEN = os.environ.get("BROKEN", "") == "1"  # 14단계: 고장 난 버전 흉내

STARTED = time.time()
lock = threading.Lock()
request_counts = {}
memory_visits = 0


def count_visit():
    """방문 수를 1 늘리고 돌려줍니다. DB_HOST가 없으면 메모리에만 셉니다."""
    global memory_visits
    if not DB_HOST:
        with lock:
            memory_visits += 1
            return memory_visits

    import psycopg  # DB를 쓸 때만 필요

    with psycopg.connect(
        host=DB_HOST,
        user=os.environ.get("DB_USER", "hello"),
        password=os.environ.get("DB_PASSWORD", ""),
        dbname=os.environ.get("DB_NAME", "hello"),
        connect_timeout=2,
    ) as conn:
        # 여러 앱이 동시에 처음 접속해도 테이블을 한 번만 만들도록 잠급니다.
        conn.execute("SELECT pg_advisory_xact_lock(1)")
        conn.execute("CREATE TABLE IF NOT EXISTS visits (id int PRIMARY KEY, n bigint NOT NULL)")
        row = conn.execute(
            "INSERT INTO visits VALUES (1, 1) "
            "ON CONFLICT (id) DO UPDATE SET n = visits.n + 1 RETURNING n"
        ).fetchone()
        return row[0]


def metrics_text():
    """Prometheus가 읽는 형식(글자)으로 숫자를 내보냅니다. 15단계에서 씁니다."""
    lines = [
        "# HELP http_requests_total 지금까지 처리한 요청 수",
        "# TYPE http_requests_total counter",
    ]
    with lock:
        for (path, status), n in sorted(request_counts.items()):
            lines.append(f'http_requests_total{{path="{path}",status="{status}"}} {n}')
    lines += [
        "# HELP app_uptime_seconds 앱이 켜져 있던 시간(초)",
        "# TYPE app_uptime_seconds gauge",
        f"app_uptime_seconds {time.time() - STARTED:.0f}",
        "# HELP app_info 앱 버전",
        "# TYPE app_info gauge",
        f'app_info{{version="{VERSION}"}} 1',
    ]
    return "\n".join(lines) + "\n"


def route(path):
    """주소(path)를 받아 (상태 코드, 내용)을 돌려줍니다."""
    if path == "/health":
        if BROKEN:
            return 500, {"status": "broken"}
        return 200, {"status": "ok"}
    if path == "/version":
        return 200, {"version": VERSION, "instance": INSTANCE}
    if path == "/":
        try:
            visits = count_visit()
        except Exception as err:
            print(f"ERROR db: {err}", file=sys.stderr, flush=True)
            return 503, {"error": "database unavailable", "instance": INSTANCE}
        return 200, {"message": "hello ops", "visits": visits, "instance": INSTANCE, "version": VERSION}
    return 404, {"error": "not found"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/metrics":
            status, body, ctype = 200, metrics_text(), "text/plain; version=0.0.4; charset=utf-8"
        else:
            status, data = route(path)
            body, ctype = json.dumps(data, ensure_ascii=False) + "\n", "application/json; charset=utf-8"
            label = path if status != 404 else "other"
            with lock:
                request_counts[(label, status)] = request_counts.get((label, status), 0) + 1
        payload = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        print(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {INSTANCE} {self.address_string()} {fmt % args}", flush=True)


def main():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    # docker stop, systemctl stop이 보내는 종료 신호를 받으면 바로 끝냅니다.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    print(f"hello-ops {VERSION} listening on {PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
