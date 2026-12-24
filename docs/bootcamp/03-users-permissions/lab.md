# 03. 사용자와 권한: 실습과제

> **상황:** 운영팀 공유 폴더와 배포 전용 계정을 만들어 달라는 요청이 왔습니다.

## 과제 1. 계정과 그룹

1. 그룹 `ops`를 만드세요.
2. 사용자 `deploy`를 만드세요. 홈 폴더가 있어야 합니다.
3. `deploy`를 `ops` 그룹에 넣고, **내 계정**도 `ops` 그룹에 넣으세요.

## 과제 2. 팀 공유 폴더

`/srv/ops-share` 폴더를 만드세요. 조건은 다음과 같습니다.

- 소유자는 `root`, 그룹은 `ops`
- `ops` 그룹은 읽고, 쓰고, 들어갈 수 있다. 그 밖의 사람은 아무것도 못 한다.
- 안에서 새로 만든 파일은 자동으로 `ops` 그룹이 된다.
- `deploy` 계정으로 `/srv/ops-share/hello.txt`를 만든다.

<details><summary>힌트</summary>

다른 사용자로 명령 한 번 실행하기: `sudo -u deploy 명령`. 리다이렉션(`>`)까지 그 사용자로 하려면 `sudo -u deploy bash -c '명령 > 파일'`.
</details>

## 과제 3. 비밀 파일

`~/ops-lab/03/secret.txt`를 만들고 **나만** 읽고 쓸 수 있게 하세요.

## 과제 4. 고장 고치기

아래를 그대로 쳐서 고장 난 상황을 만드세요.

```text
mkdir -p ~/ops-lab/03/broken
echo "읽었다면 성공" > ~/ops-lab/03/broken/data.txt
chmod 600 ~/ops-lab/03/broken
cat ~/ops-lab/03/broken/data.txt
```

내 파일인데 `Permission denied`가 나옵니다. **`sudo` 없이, 777 없이** 고치세요.
고친 뒤 이유를 `~/ops-lab/03/why.txt`에 한두 문장으로 적으세요.

## 자동 채점

```text
bash ~/course/docs/bootcamp/check.sh 3
```

## 확인 문제

1. `rwxr-x---`를 숫자로 쓰면?
2. 웹 서버를 root로 돌리면 왜 위험한가요?
3. 폴더의 `x` 권한은 무슨 뜻인가요?
4. `apt update`와 `apt upgrade`의 차이는?
5. 방금 나를 `ops` 그룹에 넣었는데 폴더에 못 들어갑니다. 왜일까요?

---
---

# 정답

## 과제 1

```bash
sudo groupadd ops
sudo useradd -m -s /bin/bash deploy
sudo usermod -aG ops deploy
sudo usermod -aG ops "$USER"
id deploy
```

`$USER`는 내 사용자 이름이 들어 있는 변수입니다.

## 과제 2

```bash
sudo mkdir -p /srv/ops-share
sudo chown root:ops /srv/ops-share
sudo chmod 2770 /srv/ops-share
sudo -u deploy bash -c 'echo hello > /srv/ops-share/hello.txt'
sudo ls -l /srv/ops-share
```

맨 앞의 `2`가 setgid입니다. `hello.txt`의 그룹이 `deploy`가 아니라 `ops`로 나오면 성공입니다.

## 과제 3

```bash
mkdir -p ~/ops-lab/03
echo "my-password" > ~/ops-lab/03/secret.txt
chmod 600 ~/ops-lab/03/secret.txt
```

## 과제 4

폴더 권한이 `600`이면 실행(`x`)이 없어 안으로 들어갈 수 없습니다. 안의 파일 권한은 상관이 없습니다.

```bash
mkdir -p ~/ops-lab/03/broken
echo "읽었다면 성공" > ~/ops-lab/03/broken/data.txt
chmod 700 ~/ops-lab/03/broken
cat ~/ops-lab/03/broken/data.txt
echo "폴더에 x 권한이 없어 안으로 들어갈 수 없었다. u+x를 주어 고쳤다." > ~/ops-lab/03/why.txt
```

## 확인 문제

1. `750`입니다. (4+2+1, 4+1, 0)
2. 웹 서버에 보안 구멍이 생기면 침입자가 웹 서버의 권한을 그대로 얻습니다. root였다면 서버 전체를 빼앗기지만, 전용 계정이라면 피해가 그 계정이 할 수 있는 일로 제한됩니다.
3. 그 폴더 안으로 들어가거나 지나갈 수 있다는 뜻입니다.
4. `update`는 패키지 목록만 새로 받고, `upgrade`는 설치된 패키지를 실제로 새 버전으로 바꿉니다.
5. 그룹은 로그인할 때 정해집니다. Ubuntu 창을 닫고 새로 열거나 `newgrp ops`를 치면 적용됩니다. `id`로 확인하세요.

➡️ 다음: [04. 프로세스와 서비스](../04-processes-services/study.md)
