# 01. 터미널 첫걸음: 실습과제

> **상황:** 오늘 입사했습니다. 첫 업무는 "내 작업 서버의 정보를 적고 작업 폴더를 정리하기"입니다.
> **준비물:** [study.md](study.md) 4번까지 마쳐 Ubuntu 창이 열리는 상태

## 과제 0. 수업 자료 받기 (따라 치기)

아직 배우지 않은 명령이지만 지금은 주문처럼 그대로 칩니다. `git`은 7단계, `sudo apt`는 3단계에서 배웁니다.

```text
sudo apt update
sudo apt install -y git curl tree
git clone https://github.com/Portuandude/linuxInfraStructure.git ~/course
ls ~/course/docs/bootcamp
```

`docs/bootcamp`가 없다고 나오면 아직 자료가 기본 브랜치에 합쳐지기 전입니다. 이때는 한 줄을 더 칩니다.

```text
cd ~/course && git checkout claude/project-thread-a5y6r6
```

## 과제 1. 작업 폴더 만들기

홈 폴더 아래에 이 모양을 만드세요. `readme.txt`에는 아무 글이나 한 줄 이상 적습니다.

```text
~/ops-lab/01/
├── notes/
│   └── readme.txt
└── logs/
```

## 과제 2. 서버 정보 적기

`~/ops-lab/01/server-info.txt`에 아래 세 가지를 **명령의 결과로** 한 줄씩 넣으세요. 손으로 옮겨 적지 않습니다.

1. 내 사용자 이름 2. 컴퓨터 이름 3. 커널 버전

<details><summary>힌트</summary>

`명령 > 파일`은 새로 쓰기, `명령 >> 파일`은 덧붙이기입니다.
</details>

## 과제 3. 복사하고 정리하기

1. `server-info.txt`를 `notes` 폴더 안에 `server-info.bak`이라는 이름으로 복사하세요.
2. `~/ops-lab/01/trash.txt`를 만들었다가 지우세요.

## 과제 4. 오류 일부러 만들기

아래 세 줄을 쳐서 나온 메시지를 읽고, 각각 무슨 뜻인지 한 문장으로 말해 보세요. (채점하지 않습니다)

```text
lss
cat ~/ops-lab/01/none.txt
cat /etc/shadow
```

## 자동 채점

```text
bash ~/course/docs/bootcamp/check.sh 1
```

## 확인 문제

1. 서버와 클라이언트의 차이를 친구에게 설명하듯 말해 보세요.
2. 인프라 엔지니어와 데브옵스 엔지니어는 무엇이 다를까요?
3. `>`와 `>>`는 어떻게 다른가요? 잘못 쓰면 어떤 사고가 날까요?
4. `/var/log`와 `var/log`는 같은 곳일까요?
5. GUI(마우스) 대신 명령을 쓰면 좋은 점 두 가지는?

---
---

# 정답

## 과제 1

```bash
mkdir -p ~/ops-lab/01/notes ~/ops-lab/01/logs
echo "내 첫 작업 폴더입니다" > ~/ops-lab/01/notes/readme.txt
```

## 과제 2

첫 줄만 `>`이고 나머지는 `>>`입니다. 모두 `>`로 쓰면 마지막 결과 한 줄만 남습니다.

```bash
cd ~/ops-lab/01
whoami > server-info.txt
hostname >> server-info.txt
uname -r >> server-info.txt
cat server-info.txt
```

## 과제 3

```bash
cp ~/ops-lab/01/server-info.txt ~/ops-lab/01/notes/server-info.bak
touch ~/ops-lab/01/trash.txt
rm ~/ops-lab/01/trash.txt
```

## 과제 4

- `lss`: `command not found`. `ls`를 잘못 쳤습니다. 그런 명령이 없다는 뜻입니다.
- `none.txt`: `No such file or directory`. 없는 파일을 열려고 했습니다.
- `/etc/shadow`: `Permission denied`. 파일은 있지만 볼 권한이 없습니다. 비밀번호 정보가 든 파일이라 관리자만 봅니다.

## 확인 문제

1. 부탁하는 쪽이 클라이언트, 부탁을 받고 답을 주는 쪽이 서버입니다. 기계 종류가 아니라 역할의 차이입니다.
2. 인프라 엔지니어는 서버·네트워크 같은 바탕을 만들고 안정적으로 지킵니다. 데브옵스 엔지니어는 그 위에서 코드가 사용자에게 가기까지의 과정(검사, 배포, 감시)을 자동화합니다. 회사에 따라 한 사람이 둘 다 하기도 합니다.
3. `>`는 기존 내용을 지우고 새로 쓰고, `>>`는 끝에 덧붙입니다. 설정 파일에 한 줄 추가하려다 `>`를 쓰면 원래 설정이 모두 사라집니다.
4. 보통 다릅니다. `/var/log`는 맨 위에서 시작하는 절대 경로이고, `var/log`는 지금 있는 폴더 안의 `var/log`입니다. 지금 위치가 `/`일 때만 같습니다.
5. 저장해 두고 똑같이 다시 실행할 수 있고(자동화), 화면이 없는 원격 서버도 다룰 수 있습니다. 무엇을 했는지 기록이 남는 것도 장점입니다.

➡️ 다음: [02. 파일과 글자 다루기](../02-files-and-text/study.md)
