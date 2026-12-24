# 09. Docker 기초

## 이번에 배울 것
- 컨테이너가 해결하는 문제
- 이미지와 컨테이너의 차이, 켜고 보고 지우는 명령
- 포트 연결과 데이터 보관

---

## 1. "제 컴퓨터에서는 되는데요"

8단계에서 앱을 손으로 배포했습니다. 서버마다 파이썬 버전이 다르고 빠진 프로그램이 있으면 어떤 서버에서는 안 됩니다.
**컨테이너**는 프로그램과 그에 필요한 것을 한 상자에 담아 **어디서 열어도 똑같이** 돌게 합니다.

| | 이미지 | 컨테이너 |
|---|---|---|
| 비유 | 붕어빵 **틀** | 틀로 찍은 **붕어빵** |
| 상태 | 바뀌지 않음 | 켜고 끄고 지울 수 있음 |
| 개수 | 하나로 | 여러 개를 만들 수 있음 |

이미지를 모아 둔 창고를 **레지스트리**라고 합니다. 가장 유명한 곳이 Docker Hub입니다.

**가상머신(VM)과 다른 점:** VM은 운영체제까지 통째로 담아 무겁고, 컨테이너는 주인 컴퓨터의 리눅스 커널을 함께 써서 가볍고 빨리 켜집니다.

## 2. 설치

먼저 8단계에서 켠 것들을 끕니다. 뒤에서 8080번을 다시 쓰기 때문입니다.

```text
sudo systemctl disable --now nginx hello-ops
```

`docker version`이 이미 잘 나오면 설치는 건너뜁니다. 없다면 [공식 문서](https://docs.docker.com/engine/install/ubuntu/)의 순서대로 설치합니다.
3단계의 "저장소"를 하나 추가하고 설치하는 과정입니다.

```text
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "$VERSION_CODENAME")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF

sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker $USER
```

Ubuntu 창을 닫았다가 다시 열면 `sudo` 없이 쓸 수 있습니다.

> ⚠️ `docker` 그룹에 들어간 사람은 사실상 관리자와 같은 힘을 갖습니다. 내 PC에서는 괜찮지만 회사 서버에서는 아무나 넣지 않습니다.
>
> Docker Desktop을 이미 쓰고 있다면 그것을 그대로 써도 됩니다. 둘을 함께 설치하지는 마세요.

## 3. 첫 컨테이너

```bash
docker run --rm hello-world
```

이 한 줄에서 ① 이미지가 내 PC에 있나 찾고 ② 없으면 창고에서 받고 ③ 컨테이너를 만들어 실행하고 ④ `--rm`이라 끝나면 지웁니다.

```bash
docker run -d --name web -p 8081:80 nginx:1.30-alpine
curl -s http://localhost:8081 | head -n 4
docker ps                       # 켜진 컨테이너
docker logs web                 # 로그
docker exec web nginx -v        # 컨테이너 안에서 명령 실행
docker stop web                 # 끄기
docker ps -a                    # 꺼진 것까지
docker rm web                   # 지우기
```

| 옵션 | 뜻 |
|---|---|
| `-d` | 뒤에서 실행 |
| `--name web` | 이름 붙이기 |
| `-p 8081:80` | **내 PC의 8081번 → 컨테이너의 80번** (밖:안) |
| `-e 이름=값` | 환경변수 |
| `-v 이름:/경로` | 데이터 보관 (아래 5번) |
| `--restart unless-stopped` | 죽거나 재부팅되면 다시 켜기 |

컨테이너 안으로 들어가 둘러보려면 `docker exec -it web sh`, 나올 때는 `exit`입니다.

## 4. 이미지 이름 읽기

```text
nginx:1.30-alpine
└ 이름  └ 태그(버전). alpine은 아주 작은 리눅스로 만들었다는 뜻
```

태그를 안 적으면 `latest`가 됩니다. `latest`는 "가장 새것"이 아니라 그저 기본 이름표이고 **내용이 언제든 바뀝니다.**
어제와 오늘 받은 것이 다를 수 있으니 운영에서는 버전을 꼭 적습니다.

## 5. 데이터는 어디에?

컨테이너를 지우면 **안에서 만든 파일도 사라집니다.** 남겨야 할 데이터는 밖에 둡니다.

| 방법 | 모양 | 쓰임 |
|---|---|---|
| **볼륨** | `-v mydata:/data` | Docker가 관리하는 저장 공간. DB 데이터 |
| **바인드 마운트** | `-v "$PWD/site:/usr/share/nginx/html:ro"` | 내 폴더를 그대로 보여 주기. 설정 파일. `:ro`는 읽기 전용 |

```bash
docker run --rm -v testvol:/data nginx:1.30-alpine sh -c 'echo saved > /data/a.txt'
docker run --rm -v testvol:/data nginx:1.30-alpine cat /data/a.txt     # 다른 컨테이너인데 보인다
docker volume ls
docker volume rm testvol
```

## 6. 안 켜질 때

1. `docker ps -a`: `Exited (1)`처럼 꺼진 이유 코드 보기
2. `docker logs 이름`: **거의 항상 여기에 답이 있습니다**
3. `docker inspect 이름`: 설정이 내가 생각한 대로인지
4. 포트 오류(`port is already allocated`)면 그 포트를 쓰는 것을 찾기: `docker ps`, `sudo ss -tlnp`

> 컨테이너는 **주 프로그램이 끝나면 함께 꺼집니다.** "켰는데 바로 꺼져요"는 대개 주 프로그램이 오류로 끝난 것입니다.

## 7. 청소

```bash
docker system df          # Docker가 쓰는 디스크 용량
```

`docker system prune`은 안 쓰는 컨테이너, 네트워크, 이름 없는 이미지를 지웁니다. 지우기 전에 무엇이 지워지는지 물어보니 읽고 답하세요.

---

## 한 줄 요약
이미지는 틀, 컨테이너는 찍어 낸 것. 컨테이너는 언제든 버릴 수 있게 하고 데이터는 볼륨에 둔다.

➡️ [실습과제](lab.md)
