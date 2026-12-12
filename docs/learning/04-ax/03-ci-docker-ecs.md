# AX 03. Docker · CI(GitHub Actions / CircleCI) · AWS ECS

> 관련 파일: `ax/Dockerfile`, `ax/docker-compose.yml`, `.github/workflows/ci.yml`(ax-test), `.circleci/config.yml`, `ax/deploy/ecs-task-definition.json`

## 1. 이번에 배울 것

- Django 앱을 운영용 Docker 이미지로 만드는 법 (멀티 스테이지, gunicorn, 정적 파일)
- 같은 파이프라인을 **GitHub Actions와 CircleCI** 두 문법으로 쓰기
- AWS ECS(Fargate)에 배포할 때 필요한 것: 태스크 정의, 비밀값, 헬스체크, 로그

## 2. 개념 설명

### 개발 서버 vs 운영 서버

`runserver`는 개발용입니다. 운영에서는 **gunicorn**(WSGI 서버)이 여러 워커로 요청을 받습니다.
gunicorn은 CSS·JS 같은 정적 파일을 내주지 않으므로 **whitenoise**가 앱 안에서 대신 제공합니다
(Nginx나 CDN 없이도 ECS에 바로 올릴 수 있음).

### 멀티 스테이지 빌드

```dockerfile
FROM python:3.13-slim AS deps      # 1단계: 패키지 설치
RUN pip install --prefix=/install -r requirements.txt
FROM python:3.13-slim              # 2단계: 설치 결과만 복사
COPY --from=deps /install /usr/local
```
빌드 도구·캐시가 최종 이미지에 남지 않아 작고 안전합니다. root가 아닌 `app` 사용자로 실행합니다.

### 설정은 환경변수로 (12-Factor)

같은 이미지가 로컬·CI·운영에서 돌려면 코드 안에 비밀번호나 주소가 있으면 안 됩니다.
`settings.py`는 전부 환경변수에서 읽고, **운영 모드에서 기본 SECRET_KEY로 뜨면 일부러 실패**하게 했습니다.

### GitHub Actions vs CircleCI — 문법만 다르다

| 하는 일 | GitHub Actions | CircleCI |
|---|---|---|
| 설정 파일 | `.github/workflows/ci.yml` | `.circleci/config.yml` |
| DB 같이 띄우기 | `services: postgres:` | `docker:` 아래 두 번째 이미지 |
| 캐시 | `setup-python`의 `cache: pip` | `restore_cache` / `save_cache` |
| 순서 지정 | `needs:` | `workflows` 의 `requires:` |

흐름은 똑같습니다: **의존성 설치 → 마이그레이션 누락 검사 → 테스트(실제 PostgreSQL) → 이미지 빌드 → 헬스체크**.

### AWS ECS (Fargate)

```
GitHub/Bitbucket ─push─▶ CI ─build─▶ ECR(이미지 저장소) ─▶ ECS 서비스 ─▶ ALB ─▶ 사용자
                                                       │
                                     Secrets Manager ──┘ (DB 비밀번호, API 키)
                                     CloudWatch Logs ◀── 컨테이너 로그
```

| 용어 | 뜻 |
|---|---|
| 태스크 정의 | "이 이미지를, 이 CPU·메모리로, 이 환경변수로 실행" 설계도 (`ecs-task-definition.json`) |
| 서비스 | 태스크를 N개 유지하고, 죽으면 다시 띄우고, 새 버전으로 교체 |
| Fargate | 서버(EC2) 관리 없이 컨테이너만 돌리는 방식 |
| `secrets` | 환경변수 값을 Secrets Manager에서 주입 → 태스크 정의에 비밀번호가 안 보임 |

배포 = 새 이미지 태그로 태스크 정의 갱신 → `aws ecs update-service`. 헬스체크(`/health/`)에 실패하면
ECS가 새 태스크를 버리고 기존 것을 유지합니다 (= 자동 롤백의 기초).

## 3. 실습

```bash
cd ax
docker compose up -d --build
docker compose ps                     # web 이 healthy 가 되는지
curl localhost:8000/health/
docker compose exec web python manage.py seed_demo
docker compose exec web python manage.py test     # 컨테이너 안에서 PostgreSQL로 테스트
docker image ls | grep ax             # 이미지 크기 확인
```

1. `DJANGO_DEBUG=false`로 바꾸고 `DJANGO_SECRET_KEY` 없이 띄우면 어떻게 되는지 `docker compose logs web` 확인
2. 모델에 필드를 하나 추가하고 마이그레이션 파일 없이 push → CI의 "마이그레이션 누락 검사"가 실패하는지 확인
3. `ecs-task-definition.json`을 읽고 `environment`와 `secrets`에 각각 무엇을 넣었는지, 왜 나눴는지 설명해 보기
4. (선택) CircleCI 무료 계정에 이 저장소를 연결해 `ax` 워크플로가 도는지 확인

## 4. 이 저장소에서 실제로 만든 것

| 파일 | 내용 |
|---|---|
| `ax/Dockerfile` | 멀티 스테이지, 비 root 실행, collectstatic, HEALTHCHECK, 시작 시 migrate |
| `ax/docker-compose.yml` | web + PostgreSQL (+ 선택: Ollama) |
| `.github/workflows/ci.yml` | `ax-test` 잡 추가 |
| `.circleci/config.yml` | 같은 파이프라인의 CircleCI 버전 + 배포 명령 예시 |
| `ax/deploy/ecs-task-definition.json` | Fargate 태스크 정의 예시 (Secrets Manager, CloudWatch, 헬스체크) |

## 5. 확인 문제 / 면접 대비

1. `runserver`를 운영에서 쓰면 안 되는 이유는?
2. 멀티 스테이지 빌드의 장점 2가지는?
3. 컨테이너를 root로 실행하면 왜 위험한가요?
4. ECS에서 DB 비밀번호를 어떻게 넘기나요? 태스크 정의 `environment`에 바로 쓰면 안 되는 이유는?
5. 배포 중 새 버전에 버그가 있으면 어떻게 되돌리나요?
6. GitHub Actions만 써 봤는데 회사는 CircleCI를 씁니다. 어떻게 적응하겠습니까? → 이 저장소의 두 설정 비교로 답하기

## 6. 다음 단계

→ [04. 업무 인터뷰에서 자동화까지](04-interview-to-automation.md): "무엇을 자동화할지" 찾는 기획 과정.
