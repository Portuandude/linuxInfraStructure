# 09. Docker 기초: 실습과제

> **상황:** 디자인팀이 "이 HTML을 잠깐 보여 줄 서버"를 부탁했습니다. 설치 없이 컨테이너로 해결하세요.

## 과제 1. 웹 페이지 컨테이너

- `~/ops-lab/09/site/index.html`에 `docker lab`이라는 글자를 넣는다.
- 이름은 `web09`, 이미지는 `nginx:1.30-alpine`, 내 PC의 **8090번**으로 연다.
- `site` 폴더를 **읽기 전용**으로 연결한다.
- 죽거나 재부팅되면 다시 켜지게 한다.
- 켜 둔 채로 HTML을 고치면 바로 바뀌는지 확인한다.

## 과제 2. 데이터가 살아남는지 확인하기

1. 볼륨 `note09`를 연결한 컨테이너에서 `/data/memo.txt`에 `survived`라고 적고 컨테이너를 지운다.
2. **새 컨테이너**로 그 파일을 읽어 결과를 `~/ops-lab/09/volume.txt`에 저장한다.

## 과제 3. 바로 꺼지는 컨테이너 고치기

```text
docker run -d --name db09 postgres:18-alpine
docker ps -a
```

`db09`가 바로 꺼집니다. 로그에서 이유를 찾아 `~/ops-lab/09/why.txt`에 적고, 지운 뒤 고쳐서 다시 켜세요.

## 과제 4. 켜진 DB에 말 걸기

`db09` 안에서 `psql -U postgres -c 'SELECT version();'`을 실행해 결과를 `~/ops-lab/09/version.txt`에 저장하세요.

## 자동 채점

```text
bash ~/course/docs/bootcamp/check.sh 9
```

채점이 끝나면 정리합니다: `docker rm -f web09 db09 && docker volume rm note09`

## 확인 문제

1. 이미지와 컨테이너의 차이는?
2. `-p 8090:80`에서 밖에서 접속하는 번호는 어느 쪽인가요?
3. 컨테이너와 가상머신의 가장 큰 차이는?
4. `latest` 태그를 운영에 쓰면 왜 위험한가요?
5. 데이터베이스 컨테이너를 볼륨 없이 돌리면 어떤 일이 생기나요?

---
---

# 정답

## 과제 1

```bash
mkdir -p ~/ops-lab/09/site
echo "<h1>docker lab</h1>" > ~/ops-lab/09/site/index.html
docker run -d --name web09 -p 8090:80 \
  -v "$HOME/ops-lab/09/site:/usr/share/nginx/html:ro" \
  --restart unless-stopped \
  nginx:1.30-alpine
sleep 1
curl http://localhost:8090
echo "<h1>docker lab v2</h1>" > ~/ops-lab/09/site/index.html
curl http://localhost:8090
```

줄 끝의 `\`는 "다음 줄까지 한 명령"이라는 뜻입니다. `\` 뒤에 빈칸이 있으면 안 됩니다.

## 과제 2

```bash
docker run --rm -v note09:/data nginx:1.30-alpine sh -c 'echo survived > /data/memo.txt'
docker run --rm -v note09:/data nginx:1.30-alpine cat /data/memo.txt > ~/ops-lab/09/volume.txt
cat ~/ops-lab/09/volume.txt
```

## 과제 3

로그에 `Database is uninitialized and superuser password is not specified`가 나옵니다. 관리자 비밀번호를 환경변수로 주지 않은 것이 원인입니다.

```bash
docker run -d --name db09 postgres:18-alpine
sleep 2
docker ps -a --filter name=db09
docker logs db09
echo "POSTGRES_PASSWORD 환경변수를 주지 않아 DB가 시작을 거부했다." > ~/ops-lab/09/why.txt
docker rm db09
docker run -d --name db09 -e POSTGRES_PASSWORD=lab-only postgres:18-alpine
sleep 8
docker ps --filter name=db09
```

## 과제 4

```bash
docker exec db09 psql -U postgres -c 'SELECT version();' > ~/ops-lab/09/version.txt
cat ~/ops-lab/09/version.txt
```

DB가 막 켜지는 중이면 접속 오류가 날 수 있습니다. 몇 초 뒤 다시 하세요. "켜졌다"와 "준비됐다"는 다릅니다. 11단계에서 다룹니다.

## 확인 문제

1. 이미지는 변하지 않는 틀, 컨테이너는 그 틀로 실행한 실체입니다. 이미지 하나로 컨테이너를 여러 개 만들 수 있습니다.
2. 왼쪽 8090이 밖(내 PC), 오른쪽 80이 컨테이너 안입니다.
3. 가상머신은 운영체제를 통째로 갖고, 컨테이너는 주인 컴퓨터의 커널을 함께 씁니다. 그래서 가볍고 빠르지만 격리는 VM이 더 강합니다.
4. 같은 이름이 가리키는 내용이 바뀌므로 다시 받는 순간 다른 버전이 켜질 수 있고, 문제가 나도 어떤 버전이었는지 알기 어렵습니다.
5. 컨테이너를 지우거나 새 버전으로 바꿀 때 데이터가 함께 사라집니다. 이미지에 따라 이름 없는 볼륨에 남기도 하지만 새 컨테이너가 자동으로 이어받지 않습니다.

➡️ 다음: [10. Dockerfile](../10-dockerfile/study.md)
