# 17. 쿠버네티스 입문

## 이번에 배울 것
- 쿠버네티스가 대신해 주는 일 (지금까지 손으로 한 것들)
- Pod, Deployment, Service
- 무중단 업데이트, 자동 복구, 되돌리기

---

## 1. 우리가 이미 겪은 문제들

| 지금까지 직접 한 일 | 쿠버네티스에서는 |
|---|---|
| 앱 세 대를 compose.yml에 하나씩 적기 (12) | `replicas: 3` |
| Nginx에 앱 목록 적고 reload (12, 14) | Service가 알아서 |
| 한 대씩 바꾸고 되돌리는 deploy.sh (14) | Deployment가 알아서 |
| 죽으면 다시 켜기 (4, 9) | 알아서. 컴퓨터가 통째로 죽으면 **다른 컴퓨터에서** 켬 |

**쿠버네티스(K8s)** 는 여러 컴퓨터를 하나로 묶어 컨테이너를 돌려 주는 관리자입니다.
"앱 3개가 있어야 한다"고 **원하는 상태**를 적어 내면, 실제가 그것과 같아지도록 끊임없이 맞춥니다.

> 작은 서비스에는 과한 도구일 수 있습니다. 컴퓨터 한두 대면 Compose로 충분할 때가 많습니다.
> "왜 쿠버네티스를 썼나요?"에 답할 수 없다면 안 쓰는 편이 낫습니다.

## 2. 구조와 용어

```text
클러스터 ┬ 컨트롤 플레인: 두뇌. 원하는 상태를 기억하고 지시한다
         └ 노드: 실제로 컨테이너를 돌리는 컴퓨터
              └ Pod: 컨테이너를 담는 가장 작은 단위
```

| 이름 | 하는 일 |
|---|---|
| **Pod** | 컨테이너 하나(가끔 여럿)를 감싼 것. **언제든 죽고 새로 생긴다.** IP도 바뀐다 |
| **Deployment** | "이 Pod를 3개 유지하고, 바꿀 때는 차례로" |
| **Service** | 바뀌는 Pod들 앞의 **바뀌지 않는 이름과 주소** |
| ConfigMap / Secret | 설정 / 비밀값 |
| Namespace | 자원을 나누는 폴더 |

Service는 이름표(**label**)로 Pod를 찾습니다. `app: hello-ops` 이름표가 붙은 Pod에게 요청을 나눠 줍니다.

## 3. 내 PC에 클러스터 만들기: kind

**kind**는 Docker 컨테이너를 노드처럼 써서 내 PC 안에 연습용 클러스터를 만듭니다.
메모리가 넉넉해야 하니 다른 서비스를 끄고 시작합니다: `cd ~/ops-lab/hello-ops && docker compose stop`

프로그램 두 개를 설치합니다. 최신 버전은 [kind](https://kind.sigs.k8s.io/docs/user/quick-start/)와
[kubectl](https://kubernetes.io/docs/tasks/tools/install-kubectl-linux/) 문서에서 확인하세요.

```text
cd /tmp
curl -Lo kind https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-linux-amd64
sudo install kind /usr/local/bin/kind
curl -LO "https://dl.k8s.io/release/v1.37.0/bin/linux/amd64/kubectl"
sudo install kubectl /usr/local/bin/kubectl

kind create cluster --name ops
kubectl get nodes
```

`STATUS`가 `Ready`가 되면 준비 끝입니다. 1분쯤 걸립니다.

> 클러스터가 만들어지지 않으면 PowerShell에서 `wsl --update`와 `wsl --shutdown`을 하고 다시 해 보세요.
> 최신 쿠버네티스는 새로운 리눅스 기능(cgroup v2)이 필요합니다. `stat -fc %T /sys/fs/cgroup`의 결과가 `cgroup2fs`면 준비된 것입니다.

## 4. 만들어 보기

내 PC의 이미지를 클러스터 안으로 넣어 주어야 합니다. 클러스터는 내 PC의 Docker와 별개이기 때문입니다.

```bash
kind load docker-image hello-ops:0.1.0 --name ops
kubectl create deployment demo --image=hello-ops:0.1.0 --replicas=2
kubectl rollout status deployment/demo --timeout=90s
kubectl get pods -o wide
```

하나를 지워 보세요.

```bash
kubectl delete "$(kubectl get pods -l app=demo -o name | head -n 1)" --wait=false
sleep 3
kubectl get pods -l app=demo
```

지웠는데 새 Pod가 생겼습니다. "2개여야 한다"는 약속을 지킨 것입니다.

## 5. YAML로 적기

실무에서는 명령으로 만들지 않고 파일로 적어 Git에 넣습니다. 모양은 늘 네 덩어리입니다.

```yaml
apiVersion: apps/v1        # 어떤 종류의 문서인가
kind: Deployment
metadata:                  # 이름표
  name: hello-ops
spec:                      # 원하는 상태
  replicas: 3
```

`kubectl apply -f 폴더/`로 제출합니다. 고치고 다시 `apply`하면 달라진 만큼만 바뀝니다.

## 6. 건강 확인 두 가지

| 프로브 | 질문 | 실패하면 |
|---|---|---|
| **readiness** | 손님을 받을 준비가 됐나? | 손님을 **보내지 않는다.** 죽이지는 않는다 |
| **liveness** | 살아 있나? | **다시 켠다** |

14단계의 한계였던 "준비 안 된 앱에도 손님이 간다"를 readiness가 해결합니다. 새 Pod가 준비되지 않으면 업데이트도 거기서 멈춥니다.

> liveness에 DB 확인을 넣지 마세요. DB가 잠깐 느려지면 멀쩡한 앱이 모두 다시 켜지며 장애가 커집니다.

## 7. 자원 정하기

```yaml
resources:
  requests:              # 최소 이만큼은 보장. 어느 노드에 놓을지 정하는 기준
    cpu: 50m             # CPU 1개의 1000분의 50
    memory: 64Mi
  limits:                # 이 이상은 못 씀
    memory: 128Mi        # 넘으면 강제로 꺼짐 (OOMKilled)
```

## 8. 안 될 때 보는 순서

```bash
kubectl get pods                                              # 1. 상태
kubectl describe pod -l app=demo | tail -n 12                 # 2. Events에 이유가 있다
kubectl logs deployment/demo --tail=5                         # 3. 앱 로그
kubectl get events --sort-by=.lastTimestamp | tail -n 5       # 4. 최근 일어난 일
```

| 상태 | 흔한 원인 |
|---|---|
| `ImagePullBackOff` | 이미지 이름 오타, `kind load`를 안 함 |
| `CrashLoopBackOff` | 앱이 켜지자마자 죽기를 반복. `kubectl logs --previous` |
| `Pending` | 놓을 자리가 없음 (자원 부족) |
| `Running`인데 `0/1` | readiness 실패 |

```bash
kubectl delete deployment demo
```

---

## 한 줄 요약
원하는 상태를 적어 내면 쿠버네티스가 끊임없이 맞춘다. 건강 확인을 제대로 적는 것이 운영자의 몫이다.

➡️ [실습과제](lab.md)
