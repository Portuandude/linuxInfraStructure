# 16. Terraform: 실습과제

> **상황:** "테스트 환경을 하나 더 만들어 주세요"가 매주 들어옵니다. 명령 하나로 만들고 지울 수 있게 하세요.

## 과제 1. 웹 서버 여러 대를 코드로

`~/ops-lab/16/env/`에 코드를 만드세요.

- `docker_network` 하나: 이름은 `tf-lab`
- `nginx:1.30-alpine` 컨테이너를 변수 `web_count`개 (기본 2). 이름은 `tf-web-0`, `tf-web-1` ...
- 내 PC의 8200번부터 차례로 연결 (`tf-web-0`은 8200, `tf-web-1`은 8201)
- `urls`라는 output으로 접속 주소 목록을 보여 준다.
- `variables.tf`, `main.tf`, `outputs.tf`로 파일을 나눈다.

<details><summary>힌트</summary>

- 네트워크 연결: 컨테이너 안에 `networks_advanced { name = ... }`
- 주소 목록: `[for i in range(var.web_count) : "http://localhost:${8200 + i}"]`
</details>

## 과제 2. 늘리기

`web_count`를 3으로 바꿔 적용하세요. **적용 전 plan**의 요약 줄(`Plan: ...`)을 `~/ops-lab/16/plan.txt`에 저장합니다.
기존 두 대가 다시 만들어지지 않아야 합니다.

## 과제 3. 드리프트

`tf-web-1`을 손으로 지우고, `plan`이 무엇을 하겠다고 하는지 확인한 뒤 되돌리세요.

## 과제 4. Git 준비

`~/ops-lab/16/env/.gitignore`에 상태 파일과 `.terraform/`이 올라가지 않게 적으세요.
`.terraform.lock.hcl`은 올려야 하는 파일입니다. 왜일까요?

## 자동 채점

3대가 켜진 상태에서 채점하세요.

```text
bash ~/course/docs/bootcamp/check.sh 16
```

끝나면 `terraform destroy`로 지우고, 남은 것이 없는지 `docker ps -a`로 확인합니다.

## 확인 문제

1. IaC의 좋은 점 세 가지는?
2. plan에 `-/+`가 보이면 무엇을 걱정해야 하나요?
3. 상태 파일을 잃어버리면 어떻게 되나요?
4. 급한 장애로 클라우드 화면에서 직접 설정을 바꿨습니다. 그다음 할 일은?
5. Terraform과 Ansible은 어떻게 나눠 쓰나요?

---
---

# 정답

## 과제 1과 4

```bash
mkdir -p ~/ops-lab/16/env && cd ~/ops-lab/16/env
cat > variables.tf <<'EOF'
variable "web_count" {
  description = "웹 서버 개수"
  type        = number
  default     = 2
}
EOF
cat > main.tf <<'EOF'
terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 4.0"
    }
  }
}

provider "docker" {}

resource "docker_network" "lab" {
  name = "tf-lab"
}

resource "docker_image" "nginx" {
  name         = "nginx:1.30-alpine"
  keep_locally = true
}

resource "docker_container" "web" {
  count = var.web_count
  name  = "tf-web-${count.index}"
  image = docker_image.nginx.image_id

  networks_advanced {
    name = docker_network.lab.name
  }

  ports {
    internal = 80
    external = 8200 + count.index
  }
}
EOF
cat > outputs.tf <<'EOF'
output "urls" {
  description = "접속 주소"
  value       = [for i in range(var.web_count) : "http://localhost:${8200 + i}"]
}
EOF
printf '.terraform/\n*.tfstate\n*.tfstate.*\n' > .gitignore
terraform init
terraform fmt -check
terraform validate
terraform apply -auto-approve
```

`.terraform.lock.hcl`에는 어떤 provider의 정확히 몇 버전을 썼는지 적혀 있습니다. 올려 두어야 다른 사람과 CI가 같은 버전을 씁니다.

## 과제 2

명령에 붙인 `-var`는 그때만 적용됩니다. 다음 `apply`에서 빠뜨리면 다시 2대로 줄어들기 때문에 `terraform.tfvars` 파일에 적어 둡니다.

```bash
echo 'web_count = 3' > terraform.tfvars
terraform plan -no-color | grep "Plan:" > ~/ops-lab/16/plan.txt
cat ~/ops-lab/16/plan.txt
terraform apply -auto-approve
```

`Plan: 1 to add, 0 to change, 0 to destroy.`가 정상입니다.

## 과제 3

```bash
docker rm -f tf-web-1
terraform plan -no-color | grep "Plan:"
terraform apply -auto-approve
docker ps --filter name=tf-web
```

## 확인 문제

1. 똑같이 다시 만들 수 있고, 변경 기록과 리뷰가 남고, 빠짐없이 지울 수 있습니다.
2. 지우고 다시 만들므로 그 자원의 데이터와 주소가 사라지고 잠깐 멈출 수 있습니다. DB나 디스크라면 멈추고 이유부터 찾습니다.
3. 실제 자원은 그대로 있지만 Terraform이 자기 것인 줄 모릅니다. 다시 적용하면 또 만들려다 이름이 겹치는 오류가 납니다. `terraform import`로 하나씩 다시 등록해야 하므로 상태 파일은 백업되는 공용 저장소에 둡니다.
4. 바꾼 내용을 코드에도 반영하고 `plan`이 "변경 없음"인지 확인합니다. 안 그러면 다음 `apply`가 그 급한 수정을 되돌려 버립니다.
5. Terraform으로 서버와 네트워크를 만들고, Ansible로 그 서버 안의 프로그램과 설정을 맞춥니다. 컨테이너를 쓰면 서버 안에서 할 일이 줄어 Ansible의 몫도 줄어듭니다.

➡️ 다음: [17. 쿠버네티스](../17-kubernetes/study.md)
