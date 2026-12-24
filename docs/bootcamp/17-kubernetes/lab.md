# 17. 쿠버네티스: 실습과제

> **상황:** 14단계에서 만든 `deploy.sh`를 쿠버네티스가 대신하게 옮기고, 정말 더 나은지 확인하세요.
> **준비:** study.md 3번의 클러스터 `ops`가 켜져 있어야 합니다. `hello-ops:0.1.0`, `0.2.0`, `0.3.0-broken` 이미지를 씁니다. (14단계)

## 과제 1. 배포 파일 쓰기

`hello-ops/k8s/deployment.yaml`과 `service.yaml`을 만들고 적용하세요.

- 이름은 둘 다 `hello-ops`, Pod 3개, 이미지는 `hello-ops:0.1.0`
- readiness와 liveness 프로브는 `/health`
- CPU·메모리 요청량과 메모리 한도
- root로 돌지 못하게 강제 (`runAsNonRoot: true`, `runAsUser: 10001`)
- 업데이트 중에도 준비된 Pod가 3개보다 줄지 않게 (`maxUnavailable: 0`)
- Service는 80번으로 받아 앱의 8000번으로

확인: `kubectl port-forward service/hello-ops 8300:80`을 켜 두고 다른 창에서 `curl http://localhost:8300/version`

## 과제 2. 무중단 업데이트

`0.2.0`으로 업데이트하고 `kubectl rollout status`로 지켜보세요.

## 과제 3. 고장 난 버전

1. `0.3.0-broken`으로 업데이트한다. 30초쯤 뒤 `kubectl get pods` 결과를 `~/ops-lab/17/broken.txt`에 저장한다.
2. 이 순간 사용자에게는 어떤 버전이 답하고 있나? 왜 그런가?
3. `kubectl rollout undo`로 되돌린다.

## 과제 4. 자동 복구

Pod 하나를 지우고 다시 3개가 되는 데 몇 초가 걸리는지 보세요.

## 과제 5. 커밋

파일의 이미지 버전이 **지금 돌고 있는 것과 같아야** 합니다. `0.2.0`으로 고쳐 커밋하세요.

## 자동 채점

```text
bash ~/course/docs/bootcamp/check.sh 17
```

끝나면 `kind delete cluster --name ops`로 지웁니다.

## 확인 문제

1. Pod를 직접 만들지 않고 Deployment로 만드는 이유는?
2. Pod의 IP로 바로 접속하지 않고 Service를 쓰는 이유는?
3. readiness와 liveness의 차이는?
4. 3개의 Pod에서 `/`를 부르면 `visits`가 뒤죽박죽입니다. 왜이고, 어떻게 고치나요?
5. 우리 팀은 서버 두 대에 앱이 하나입니다. 쿠버네티스를 도입할까요?

---
---

# 정답

## 과제 1

```bash
for tag in 0.1.0 0.2.0 0.3.0-broken; do kind load docker-image "hello-ops:$tag" --name ops; done
cd ~/ops-lab/hello-ops
mkdir -p k8s ~/ops-lab/17
cat > k8s/deployment.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: hello-ops
  labels:
    app: hello-ops
spec:
  replicas: 3
  selector:
    matchLabels:
      app: hello-ops
  strategy:
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: hello-ops
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
      containers:
        - name: app
          image: hello-ops:0.1.0
          ports:
            - containerPort: 8000
          readinessProbe:
            httpGet:
              path: /health
              port: 8000
            periodSeconds: 3
          livenessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 10
            periodSeconds: 10
          resources:
            requests:
              cpu: 50m
              memory: 64Mi
            limits:
              memory: 128Mi
EOF
cat > k8s/service.yaml <<'EOF'
apiVersion: v1
kind: Service
metadata:
  name: hello-ops
spec:
  selector:
    app: hello-ops
  ports:
    - port: 80
      targetPort: 8000
EOF
kubectl apply -f k8s/
kubectl rollout status deployment/hello-ops --timeout=90s
kubectl get pods,service
kubectl port-forward service/hello-ops 8300:80 > /dev/null 2>&1 &
sleep 2
curl -s http://localhost:8300/version
```

`maxSurge: 1`은 업데이트 때 잠깐 하나 더 띄워도 된다는 뜻입니다. 새것이 준비된 뒤에 옛것을 끄므로 늘 3개가 유지됩니다.

`port-forward`는 시작할 때 고른 **Pod 하나에만** 연결되는 연습용 통로입니다. 그 Pod가 사라지면 끊기고, 여러 Pod에 나눠지지도 않습니다. 끊기면 다시 켜세요.

## 과제 2

```bash
kubectl set image deployment/hello-ops app=hello-ops:0.2.0
kubectl rollout status deployment/hello-ops --timeout=120s
kubectl rollout history deployment/hello-ops
```

## 과제 3

```bash
kubectl set image deployment/hello-ops app=hello-ops:0.3.0-broken
sleep 25
kubectl get pods | tee ~/ops-lab/17/broken.txt
kubectl rollout undo deployment/hello-ops
kubectl rollout status deployment/hello-ops --timeout=90s
```

새 Pod 하나가 `0/1`(준비 안 됨)에서 멈추고 옛 `0.2.0` 세 개는 그대로입니다. 새것이 준비되지 않으면 옛것을 끄지 않기 때문에
사용자는 계속 **0.2.0**의 답을 받습니다. 다만 쿠버네티스는 **멈추기만 하고 스스로 되돌리지는 않습니다.** 되돌리기는 사람이나 배포 도구의 몫입니다.

`undo` 때 `previously managed with 'kubectl apply'`라는 경고가 나올 수 있습니다. 파일과 실제가 달라졌다는 안내이고, 과제 5에서 파일을 맞추면 됩니다.

## 과제 4

```bash
kubectl delete "$(kubectl get pods -l app=hello-ops -o name | head -n 1)" --wait=false
kubectl rollout status deployment/hello-ops --timeout=60s
sleep 5
kubectl get pods -l app=hello-ops
```

## 과제 5

```bash
sed -i 's/image: hello-ops:0.1.0/image: hello-ops:0.2.0/' k8s/deployment.yaml
kubectl diff -f k8s/ && echo "파일과 실제가 같다"
git add k8s
git commit -m "feat: 쿠버네티스 배포 파일 추가"
pkill -f "port-forward service/hello-ops"
```

`kubectl set image`는 연습용으로 썼습니다. 실무에서는 **파일을 고쳐 커밋하고 `apply`** 합니다. 안 그러면 16단계에서 본 드리프트가 생깁니다.
저장소의 파일과 클러스터를 자동으로 맞춰 주는 도구(Argo CD, Flux)를 쓰는 방식이 **GitOps**입니다.

## 확인 문제

1. Pod는 죽으면 그대로 끝입니다. Deployment는 개수를 유지하고, 차례로 업데이트하고, 되돌려 줍니다.
2. Pod는 새로 생길 때마다 IP가 바뀝니다. Service는 바뀌지 않는 이름을 주고 준비된 Pod에만 나눠 줍니다.
3. readiness가 실패하면 손님만 보내지 않고, liveness가 실패하면 컨테이너를 다시 켭니다.
4. DB를 연결하지 않아 Pod마다 자기 메모리에 따로 세기 때문입니다. 12단계처럼 상태를 DB로 옮기고 `DB_HOST`와 Secret으로 비밀번호를 줍니다.
5. 대개 이릅니다. 배우고 운영하는 비용이 큽니다. Compose나 관리형 서비스로 시작하고, 서비스와 서버가 늘어 손으로 감당하기 어려워질 때 도입합니다.

➡️ 마지막: [18. 졸업 과제](../18-capstone/README.md)
