#!/usr/bin/env bash
# 실습과제 자동 채점.  사용법: bash check.sh 단계번호   (예: bash check.sh 3)
# 시스템 설정은 바꾸지 않습니다. 6·14단계는 여러분이 만든 스크립트를 실행해 봅니다.
set -u

LAB="${LAB:-$HOME/ops-lab}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT="$LAB/hello-ops"
pass=0
fail=0

# check "설명" "실패했을 때 볼 곳" 명령...
check() {
  local name="$1" hint="$2"
  shift 2
  if "$@" >/dev/null 2>&1; then
    printf '  ✅ %s\n' "$name"
    pass=$((pass + 1))
  else
    printf '  ❌ %s\n     → %s\n' "$name" "$hint"
    fail=$((fail + 1))
  fi
}

sh_() { bash -c "$1"; }                                  # 파이프가 든 조건용
has() { grep -Eq -- "$2" "$1"; }                         # has 파일 패턴
answer() { [ "$(sed -n "s/^$2=//p" "$1" | tr -d '[:space:]')" = "$3" ]; }
http() { curl -s -m 5 "$1" | grep -Eq -- "$2"; }         # http 주소 패턴
code() { [ "$(curl -s -m 5 -o /dev/null -w '%{http_code}' "$1")" = "$2" ]; }
inspect() { [ "$(docker inspect -f "$2" "$1")" = "$3" ]; } # inspect 이름 형식 값
min_lines() { [ "$(grep -c . "$1")" -ge "$2" ]; }

step1() {
  local d="$LAB/01"
  check "폴더 notes, logs" "mkdir -p" test -d "$d/notes" -a -d "$d/logs"
  check "readme.txt에 내용이 있다" "echo \"글\" > 파일" test -s "$d/notes/readme.txt"
  check "server-info.txt 1번째 줄: 사용자 이름" "whoami의 결과여야 합니다" sh_ "[ \"\$(sed -n 1p '$d/server-info.txt')\" = \"\$(whoami)\" ]"
  check "server-info.txt 2번째 줄: 컴퓨터 이름" ">>로 덧붙였나요?" sh_ "[ \"\$(sed -n 2p '$d/server-info.txt')\" = \"\$(hostname)\" ]"
  check "server-info.txt 3번째 줄: 커널 버전" "uname -r" sh_ "[ \"\$(sed -n 3p '$d/server-info.txt')\" = \"\$(uname -r)\" ]"
  check "백업 파일이 원본과 같다" "cp 원본 notes/server-info.bak" cmp "$d/server-info.txt" "$d/notes/server-info.bak"
  check "trash.txt가 없다" "rm" sh_ "[ -d '$d' ] && [ ! -e '$d/trash.txt' ]"
}

step2() {
  local d="$LAB/02" log="$HERE/starter/access-log.txt"
  check "total" "wc -l" answer "$d/answers.txt" total "$(wc -l < "$log" | tr -d ' ')"
  check "errors" "awk '\$9 == 500'" answer "$d/answers.txt" errors "$(awk '$9==500' "$log" | wc -l | tr -d ' ')"
  check "top_ip" "awk → sort → uniq -c → sort -rn" answer "$d/answers.txt" top_ip "$(awk '{print $1}' "$log" | sort | uniq -c | sort -rn | awk 'NR==1{print $2}')"
  check "error_path" "500인 줄의 7번째 칸" answer "$d/answers.txt" error_path "$(awk '$9==500{print $7}' "$log" | sort -u)"
  check "not_found" "awk '\$9 == 404'" answer "$d/answers.txt" not_found "$(awk '$9==404' "$log" | wc -l | tr -d ' ')"
  check "errors.txt에 500 오류 줄만 있다" "크기가 500으로 시작하는 줄이 섞이지 않았나요?" sh_ "diff <(awk '\$9==500' '$log') '$d/errors.txt'"
  check "top3.txt가 많은 순서로 3줄" "head -n 3" sh_ "diff <(awk '{print \$1}' '$log' | sort | uniq -c | sort -rn | head -3 | awk '{print \$1,\$2}') <(awk '{print \$1,\$2}' '$d/top3.txt')"
  check "report.txt가 3줄 이상" "무엇이, 얼마나, 어디서" min_lines "$d/report.txt" 3
}

step3() {
  local d="$LAB/03"
  check "그룹 ops" "sudo groupadd ops" getent group ops
  check "사용자 deploy와 홈 폴더" "useradd -m" sh_ "id deploy && [ -d /home/deploy ]"
  check "deploy가 ops 그룹" "usermod -aG" sh_ "id -nG deploy | grep -qw ops"
  check "내 계정이 ops 그룹" "usermod -aG ops \$USER" sh_ "id -nG \"\$(whoami)\" | grep -qw ops"
  check "/srv/ops-share 소유자와 권한(root:ops 2770)" "chown, chmod 2770" sh_ "[ \"\$(stat -c '%U:%G %a' /srv/ops-share)\" = 'root:ops 2770' ]"
  # 방금 그룹에 들어온 사람은 다시 로그인해야 폴더에 들어갈 수 있어 sg로 확인합니다.
  check "hello.txt는 deploy가 만들었고 그룹은 ops" "sudo -u deploy bash -c '...'. 채점은 ops 그룹 권한으로 확인합니다" sh_ "[ \"\$(sg ops -c 'stat -c %U:%G /srv/ops-share/hello.txt')\" = 'deploy:ops' ]"
  check "secret.txt는 나만 읽고 쓴다" "chmod 600" sh_ "[ \"\$(stat -c %a '$d/secret.txt')\" = 600 ]"
  check "broken/data.txt를 읽을 수 있다" "폴더에 필요한 권한은?" cat "$d/broken/data.txt"
  check "broken 폴더를 777로 열지 않았다" "필요한 만큼만" sh_ "[ -d '$d/broken' ] && [ \"\$(stat -c %a '$d/broken')\" != 777 ]"
  check "why.txt" "이유를 한두 문장으로" test -s "$d/why.txt"
}

step4() {
  local d="$LAB/04"
  check "notice가 켜져 있다" "systemctl status notice" systemctl is-active notice
  check "notice가 부팅 때 켜진다" "systemctl enable" systemctl is-enabled notice
  check "notice가 www-data로 돈다" "User=www-data" sh_ "[ \"\$(systemctl show -p User --value notice)\" = www-data ]"
  check "notice가 죽으면 다시 켜진다" "Restart=always" sh_ "[ \"\$(systemctl show -p Restart --value notice)\" = always ]"
  check "8100번 포트가 'notice ok'로 답한다" "journalctl -u notice" http http://localhost:8100 'notice ok'
  check "pid.txt의 before와 after가 다르다" "죽인 뒤 2초 넘게 기다렸나요? after가 0이면 안 됩니다" sh_ ". '$d/pid.txt' && [ \"\$before\" -gt 0 ] && [ \"\$after\" -gt 0 ] && [ \"\$before\" != \"\$after\" ]"
  check "diagnosis.txt에 원인 코드" "journalctl -u sick에서 status= 찾기" has "$d/diagnosis.txt" '200|CHDIR'
  check "sick이 고쳐져 8101에서 답한다" "없는 것을 만들고 restart" code http://localhost:8101 200
}

step5() {
  local d="$LAB/05"
  check "gateway" "ip route의 default via 뒤" answer "$d/network.txt" gateway "$(ip route | awk '/^default/{print $3; exit}')"
  check "notice_process" "sudo ss -tlnp | grep 8100" has "$d/network.txt" '^notice_process=python3'
  check "hosts_24, hosts_26" "2의 (32-숫자)제곱 - 2" sh_ "grep -qx 'hosts_24=254' '$d/network.txt' && grep -qx 'hosts_26=62' '$d/network.txt'"
  check "case1" "curl의 오류 문장을 다시 읽어 보세요" answer "$d/diagnosis.txt" case1 dns
  check "case2" "curl의 오류 문장을 다시 읽어 보세요" answer "$d/diagnosis.txt" case2 port
  check "case3" "서버가 대답은 했나요?" answer "$d/diagnosis.txt" case3 path
  check "http://notice.lab:8100이 열린다" "/etc/hosts (WSL을 다시 열면 지워질 수 있음)" http http://notice.lab:8100 'notice ok'
  check "local-only.txt에 127.0.0.1:8102" "--bind 127.0.0.1" has "$d/local-only.txt" '127\.0\.0\.1:8102'
}

step6() {
  local s="$LAB/06/backup.sh" t
  t="$(mktemp -d)"
  mkdir -p "$t/my data" && echo "sample" > "$t/my data/a.txt"
  if [ -f "$s" ]; then
    for _ in 1 2 3 4; do bash "$s" "$t/my data" "$t/out/dir" >/dev/null 2>&1; sleep 1.1; done
  fi
  check "안전장치 set -euo pipefail" "둘째 줄에 넣기" has "$s" '^set -euo pipefail'
  check "없던 저장 폴더를 만들고 백업한다" "mkdir -p, tar -czf" sh_ "ls '$t'/out/dir/backup-????????-??????.tar.gz"
  check "이름에 빈칸이 있는 폴더도 백업된다" "변수를 \"\$src\"처럼 감싸기" sh_ "tar -xzOf \"\$(ls -1t '$t'/out/dir/backup-*.tar.gz | head -1)\" --wildcards '*a.txt' | grep -q sample"
  check "4번 돌려도 3개만 남는다" "ls -1t | tail -n +4" sh_ "[ \"\$(ls '$t'/out/dir | wc -l)\" -eq 3 ]"
  check "원본이 없으면 종료 코드 1" "exit 1" sh_ "[ -f '$s' ]; bash '$s' '$t/none' '$t/out2'; [ \$? -eq 1 ]"
  check "복구한 파일이 원본과 같다" "tar -xzf ... -C restored" sh_ "f=\$(find '$LAB/06/restored' -name answers.txt | head -1); [ -n \"\$f\" ] && cmp \"\$f\" '$LAB/02/answers.txt'"
  check "매일 02:30 예약" "crontab -l" sh_ "crontab -l | grep -Eq '^30 +0?2 +\* +\* +\* .*backup\.sh'"
  rm -rf "$t"
}

step7() {
  local p="$PROJECT"
  check "main 브랜치의 저장소" "git init -b main" sh_ "git -C '$p' rev-parse --verify main"
  check "앱이 커밋되어 있다" "git add app" sh_ "git -C '$p' ls-files --error-unmatch app/app.py README.md .gitignore"
  check ".env는 있지만 커밋되지 않았다" ".gitignore" sh_ "[ -f '$p/.env' ] && [ -z \"\$(git -C '$p' log --all --oneline -- .env)\" ] && git -C '$p' check-ignore .env"
  check "런북 3줄 이상" "docs/runbook.md" min_lines "$p/docs/runbook.md" 3
  check "합친 기록이 2개 이상" "git merge --no-ff" sh_ "[ \"\$(git -C '$p' rev-list --merges --count main)\" -ge 2 ]"
  check "충돌을 port: 8080으로 해결" "표시 줄(<<<<, ====, >>>>)이 남지 않았나요?" sh_ "grep -q '^port: 8080\$' '$p/README.md' && ! grep -Eq '^(<<<<<<<|=======|>>>>>>>|port: 9000)' '$p/README.md'"
  check "GitHub 연결" "git remote add origin ..." sh_ "git -C '$p' remote get-url origin | grep -q github.com"
}

step8() {
  local p="$PROJECT"
  check "hello-ops 서비스가 켜져 있고 부팅 때도 켜진다" "systemctl enable --now hello-ops" sh_ "systemctl is-active hello-ops && systemctl is-enabled hello-ops"
  check "hello-ops가 www-data로 돈다" "User=www-data" sh_ "[ \"\$(systemctl show -p User --value hello-ops)\" = www-data ]"
  check "Nginx 설정 문법이 맞다" "sudo nginx -t" sudo nginx -t
  check "8080 첫 화면" "/var/www/hello-ops/index.html" http http://localhost:8080/ 'hello-ops'
  check "/api/health가 앱에 전달된다" "proxy_pass 끝의 / 를 확인" http http://localhost:8080/api/health '"ok"'
  check "/api/version이 0.0.1" "Environment=APP_VERSION=0.0.1" http http://localhost:8080/api/version '0\.0\.1'
  check "502.txt에 원인 문장" "/var/log/nginx/error.log" has "$LAB/08/502.txt" 'Connection refused'
  check "점검 페이지 설정" "error_page 502 ..." sh_ "sudo nginx -T | grep -Eq 'error_page.*502' && grep -rq '점검' /var/www/hello-ops"
  check "배포 설정이 커밋되어 있다" "deploy/ 폴더" sh_ "git -C '$p' ls-files --error-unmatch deploy/nginx-host.conf deploy/hello-ops.service"
}

step9() {
  local d="$LAB/09"
  check "web09가 8090에서 답한다" "docker logs web09" http http://localhost:8090 'docker lab'
  check "site 폴더가 읽기 전용" "-v ...:ro" sh_ "[ \"\$(docker inspect -f '{{range .Mounts}}{{if eq .Destination \"/usr/share/nginx/html\"}}{{.RW}}{{end}}{{end}}' web09)\" = false ]"
  check "web09가 다시 켜지게 설정됨" "--restart unless-stopped" sh_ "docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' web09 | grep -Eq 'unless-stopped|always'"
  check "볼륨 note09가 있다" "-v note09:/data" docker volume inspect note09
  check "volume.txt에 survived" "새 컨테이너로 읽었나요?" has "$d/volume.txt" survived
  check "why.txt에 원인" "docker logs db09" has "$d/why.txt" '(PASSWORD|password|비밀번호)'
  check "db09가 켜져 있다" "docker ps -a" inspect db09 '{{.State.Running}}' true
  check "version.txt" "docker exec db09 psql ..." has "$d/version.txt" 'PostgreSQL 18'
}

step10() {
  local p="$PROJECT"
  check "이미지 hello-ops:0.1.0" "docker build -t hello-ops:0.1.0 ." docker image inspect hello-ops:0.1.0
  check "root로 돌지 않는다" "USER" sh_ "u=\$(docker run --rm --entrypoint id hello-ops:0.1.0 -u); [ -n \"\$u\" ] && [ \"\$u\" -ne 0 ]"
  check "테스트와 .env가 이미지에 없다" ".dockerignore" sh_ "f=\$(docker run --rm --entrypoint ls hello-ops:0.1.0 -a /app) && ! echo \"\$f\" | grep -Eq 'test_app|\.env'"
  check "requirements를 app.py보다 먼저 복사" "층의 순서" sh_ "awk '/^COPY/ && /requirements/ {r=NR} /^COPY/ && /app\.py/ && !/requirements/ {a=NR} END {exit !(r && a && r<a)}' '$p/app/Dockerfile'"
  check "8010에서 버전 0.1.0으로 답한다" "--build-arg APP_VERSION=0.1.0" http http://localhost:8010/version '0\.1\.0'
  check "hello10이 healthy" "HEALTHCHECK. 켜고 10초쯤 기다리기" inspect hello10 '{{.State.Health.Status}}' healthy
  check "cache.txt" "CACHED 단계를 적기" test -s "$LAB/10/cache.txt"
  check "커밋됨" "git add app/Dockerfile app/.dockerignore" sh_ "git -C '$p' ls-files --error-unmatch app/Dockerfile app/.dockerignore"
}

dc() { (cd "$PROJECT" && docker compose "$@"); }
export -f dc
export PROJECT

step11() {
  local p="$PROJECT"
  check "compose.yml 문법" "docker compose config" dc config -q
  check "app이 8080에서 답한다" "docker compose logs app" http http://localhost:8080/ '"visits"'
  check "방문 수가 늘어난다" "DB 연결 확인" sh_ "n() { curl -s localhost:8080/ | grep -o '\"visits\": [0-9]*' | grep -o '[0-9]*'; }; a=\$(n); b=\$(n); [ \"\$b\" -gt \"\$a\" ]"
  check "방문 수가 DB에 저장된다" "DB_HOST=db" sh_ "dc exec -T db psql -U hello -d hello -tAc 'SELECT n FROM visits' | grep -Eq '[1-9]'"
  check "db가 healthy" "healthcheck, pg_isready" sh_ "[ \"\$(docker inspect -f '{{.State.Health.Status}}' \$(dc ps -q db))\" = healthy ]"
  check "db 포트를 밖으로 열지 않았다" "db에서 ports: 지우기" sh_ "id=\$(dc ps -q db); [ -n \"\$id\" ] && [ -z \"\$(docker port \$id)\" ]"
  check "볼륨을 쓴다" "db_data:/var/lib/postgresql" sh_ "docker inspect -f '{{range .Mounts}}{{.Name}} {{.Destination}};{{end}}' \$(dc ps -q db) | grep -Eq 'db_data /var/lib/postgresql(/data)?;'"
  check "껐다 켜도 숫자가 이어졌다" "persist.txt의 after > before" sh_ ". '$LAB/11/persist.txt' && [ \"\$after\" -gt \"\$before\" ]"
  check "비밀번호가 compose.yml에 직접 적혀 있지 않다" "\${DB_PASSWORD:?...}" sh_ "grep -q '\${DB_PASSWORD' '$p/compose.yml' && pw=\$(sed -n 's/^DB_PASSWORD=//p' '$p/.env') && [ -n \"\$pw\" ] && ! grep -qF -- \"\$pw\" '$p/compose.yml'"
  check "compose.yml, .env.example이 커밋됨" "git add" sh_ "git -C '$p' ls-files --error-unmatch compose.yml .env.example"
}

step12() {
  local p="$PROJECT"
  check "앱 세 대가 돌아가며 답한다" "upstream에 app1~3" sh_ "[ \"\$(for i in \$(seq 12); do curl -s -m 5 localhost:8080/version; done | grep -o '\"instance\": \"[^\"]*\"' | sort -u | wc -l)\" -eq 3 ]"
  check "lb만 밖으로 열려 있다" "app의 ports: 지우기" sh_ "[ -n \"\$(docker port \$(dc ps -q lb))\" ] && for s in app1 app2 app3 db; do [ -z \"\$(docker port \$(dc ps -q \$s))\" ] || exit 1; done"
  check "실패하면 다음 앱으로 넘긴다" "proxy_next_upstream" has "$p/nginx/default.conf" 'proxy_next_upstream +error'
  check "loadcheck.sh가 성공을 센다" "성공=.. 실패=.." sh_ "bash '$p/scripts/loadcheck.sh' 10 | grep -Eq '성공=10 +실패=0'"
  check "loadcheck.sh가 실패하면 종료 코드로 알린다" "실패가 있으면 exit 1" sh_ "[ -f '$p/scripts/loadcheck.sh' ] && ! bash '$p/scripts/loadcheck.sh' 1 http://localhost:1/"
  check "장애 보고서" "영향, 원인, 재발 방지" sh_ "f='$p/docs/incidents/db-down.md'; grep -q 영향 \$f && grep -q 원인 \$f && grep -Eq '재발 ?방지' \$f"
  check "커밋됨" "git add ." sh_ "git -C '$p' ls-files --error-unmatch nginx/default.conf scripts/loadcheck.sh docs/incidents/db-down.md"
}

step13() {
  local p="$PROJECT" w="$PROJECT/.github/workflows/ci.yml"
  check "ci.yml이 커밋되어 있다" ".github/workflows/ci.yml" git -C "$p" ls-files --error-unmatch .github/workflows/ci.yml
  check "PR과 push에서 실행" "on:" sh_ "grep -q 'pull_request' '$w' && grep -q 'push:' '$w'"
  check "권한은 읽기만" "permissions: contents: read" has "$w" 'contents: read'
  check "단위 테스트를 돌린다" "python3 -m unittest" has "$w" 'unittest'
  check "스크립트와 Compose를 검사한다" "shellcheck, docker compose config" sh_ "grep -q shellcheck '$w' && grep -Eq 'compose.* config' '$w'"
  check "이미지는 테스트 뒤에 만든다" "needs: test" sh_ "grep -Eq 'needs:.*test' '$w' && grep -q 'docker build' '$w'"
  check "켜서 /health를 확인한다" "스모크 테스트" has "$w" '/health'
  check "테스트가 내 PC에서 통과한다" "cd app && python3 -m unittest" sh_ "cd '$p/app' && python3 -m unittest"
  check "red.txt에 실패한 테스트 이름" "test_...로 시작하는 이름" has "$LAB/13/red.txt" 'test_health'
}

versions() { for _ in $(seq 12); do curl -s -m 5 localhost:8080/version; done | grep -o '"version": "[^"]*"' | sort -u; }
export -f versions

step14() {
  local p="$PROJECT" out
  check "이미지 버전을 밖에서 정한다" "\${TAG:-0.1.0}" sh_ "grep -Eq 'image:.*[$][{]TAG' '$p/compose.yml'"
  check "세 앱이 모두 0.2.0" "bash scripts/deploy.sh 0.2.0" sh_ "[ \"\$(versions)\" = '\"version\": \"0.2.0\"' ]"
  check ".env의 TAG가 0.2.0" "성공하면 .env를 바꾸기" has "$p/.env" '^TAG=0\.2\.0$'
  check "고장 난 이미지 준비" "hello-ops:0.3.0-broken" docker image inspect hello-ops:0.3.0-broken
  if [ "$fail" -eq 0 ]; then
    echo "  … 고장 난 버전을 배포해 보는 중 (최대 1분 30초)"
    out="$(cd "$p" && bash scripts/deploy.sh 0.3.0-broken 2>&1)"
    check "고장 난 버전 배포는 실패로 끝난다" "exit 1" test $? -ne 0
    check "0.2.0으로 되돌아왔다" "롤백. 출력: ${out: -120}" sh_ "[ \"\$(versions)\" = '\"version\": \"0.2.0\"' ]"
    check ".env의 TAG는 그대로" "실패하면 바꾸지 않기" has "$p/.env" '^TAG=0\.2\.0$'
  else
    echo "  … 위 항목을 먼저 고치면 롤백 시험을 진행합니다."
  fi
  check "result.txt" "두 배포의 loadcheck 결과" sh_ "[ \"\$(grep -c '성공=' '$LAB/14/result.txt')\" -ge 2 ]"
  check "publish job (main push에서만, packages: write)" "needs, if, permissions" sh_ "w='$p/.github/workflows/ci.yml'; grep -q 'packages: write' \$w && grep -q 'refs/heads/main' \$w && grep -Eq 'docker push|push: true' \$w"
}

prom() { curl -sG -m 5 http://localhost:9090/api/v1/query --data-urlencode "query=$1"; }
export -f prom
query() { local q; q="$(sed -n "s/^$1=//p" "$LAB/15/queries.txt")"; [ -n "$q" ] && prom "$q" | grep -Eq -- "$2"; }

step15() {
  local p="$PROJECT"
  check "Prometheus가 켜져 있다" "docker compose logs prometheus" code http://localhost:9090/-/ready 200
  check "앱 세 대를 모두 수집한다" "/targets 화면에서 오류 글 보기" sh_ "prom 'sum(up{job=\"hello-ops\"})' | grep -q '\"3\"'"
  check "alive 질의" "up{job=...}" query alive '"3"\]'
  check "traffic 질의" "sum(rate(...[1m]))" query traffic '"value":\['
  check "by_path 질의" "sum by (path)" query by_path '"path":"/health"'
  check "알림 규칙 두 개가 올라와 있다" "rule_files, alerts.yml" sh_ "r=\$(curl -s localhost:9090/api/v1/rules); echo \"\$r\" | grep -q InstanceDown && echo \"\$r\" | grep -q HighErrorRate"
  check "InstanceDown이 실제로 울렸다" "alert.json에 firing이 있어야 합니다" sh_ "grep -q InstanceDown '$LAB/15/alert.json' && grep -q '\"state\":\"firing\"' '$LAB/15/alert.json'"
  check "Grafana가 켜져 있다" "docker compose logs grafana" code http://localhost:3000/api/health 200
  check "모니터링 포트는 내 PC에서만" "127.0.0.1:9090:9090" sh_ "docker port \$(dc ps -q prometheus) | grep -q '127.0.0.1:9090' && ! docker port \$(dc ps -q prometheus) | grep -q '0.0.0.0'"
  check "커밋됨" "git add monitoring compose.monitoring.yml" sh_ "git -C '$p' ls-files --error-unmatch monitoring/prometheus.yml monitoring/alerts.yml compose.monitoring.yml"
}

step16() {
  local d="$LAB/16/env"
  check "파일이 나뉘어 있다" "variables.tf, main.tf, outputs.tf" test -f "$d/variables.tf" -a -f "$d/main.tf" -a -f "$d/outputs.tf"
  check "terraform validate" "cd $d && terraform validate" terraform -chdir="$d" validate
  check "세 대가 8200~8202에서 답한다" "web_count = 3" sh_ "for p in 8200 8201 8202; do curl -sf -m 5 localhost:\$p >/dev/null || exit 1; done"
  check "tf-lab 네트워크에 붙어 있다" "networks_advanced" sh_ "docker inspect -f '{{json .NetworkSettings.Networks}}' tf-web-0 | grep -q tf-lab"
  check "urls 출력" "output \"urls\"" sh_ "terraform -chdir='$d' output -json urls | grep -q '8202'"
  check "늘릴 때 기존 것을 지우지 않았다" "plan.txt" has "$LAB/16/plan.txt" '1 to add, 0 to change, 0 to destroy'
  check "코드와 실제가 일치한다(드리프트 없음)" "terraform plan이 No changes여야 함" terraform -chdir="$d" plan -detailed-exitcode
  check "상태 파일이 Git에서 제외된다" ".gitignore" sh_ "grep -q 'tfstate' '$d/.gitignore' && grep -q '\.terraform/' '$d/.gitignore'"
}

k() { kubectl --context kind-ops "$@"; }
export -f k

step17() {
  local p="$PROJECT"
  check "클러스터 kind-ops" "kind create cluster --name ops" k get nodes
  check "앱 3개가 준비됨" "kubectl get pods" sh_ "[ \"\$(k get deploy hello-ops -o jsonpath='{.status.readyReplicas}')\" = 3 ]"
  check "지금 이미지는 0.2.0" "kubectl rollout undo" sh_ "[ \"\$(k get deploy hello-ops -o jsonpath='{.spec.template.spec.containers[0].image}')\" = hello-ops:0.2.0 ]"
  check "readiness, liveness 프로브" "/health" sh_ "k get deploy hello-ops -o json | grep -q readinessProbe && k get deploy hello-ops -o json | grep -q livenessProbe"
  check "메모리와 CPU 요청량, 메모리 한도" "resources" sh_ "[ -n \"\$(k get deploy hello-ops -o jsonpath='{.spec.template.spec.containers[0].resources.requests.cpu}')\" ] && [ -n \"\$(k get deploy hello-ops -o jsonpath='{.spec.template.spec.containers[0].resources.limits.memory}')\" ]"
  check "root가 아닌 계정을 강제" "runAsNonRoot, runAsUser" sh_ "k get deploy hello-ops -o json | grep -q '\"runAsNonRoot\": true'"
  check "Service가 앱 3개를 찾았다" "selector와 labels가 같은지" sh_ "[ \"\$(k get endpointslices -l kubernetes.io/service-name=hello-ops -o jsonpath='{.items[*].endpoints[*].addresses[0]}' | wc -w)\" -eq 3 ]"
  check "배포를 세 번 이상 했다(업데이트, 고장, 되돌리기)" "rollout history" sh_ "[ \"\$(k get deploy hello-ops -o jsonpath='{.metadata.annotations.deployment\\.kubernetes\\.io/revision}')\" -ge 4 ]"
  check "기록: broken.txt" "고장 난 배포 중의 kubectl get pods" has "$LAB/17/broken.txt" '0/1'
  check "커밋됨" "git add k8s" sh_ "git -C '$p' ls-files --error-unmatch k8s/deployment.yaml k8s/service.yaml"
}

case "${1:-}" in
  [1-9] | 1[0-7]) ;;
  18) echo "18단계는 자동 채점이 없습니다. 18-capstone/README.md의 평가표로 스스로 채점하세요."; exit 0 ;;
  *) echo "사용법: bash check.sh 단계번호 (1~17)"; exit 2 ;;
esac

echo "[$1단계 채점]"
"step$1"
echo
echo "통과 $pass개, 실패 $fail개"
if [ "$fail" -eq 0 ]; then
  echo "🎉 모두 통과! 확인 문제까지 말로 답했다면 다음 단계로 가세요."
else
  echo "위의 → 힌트를 보고 고친 뒤 다시 채점하세요."
  exit 1
fi
