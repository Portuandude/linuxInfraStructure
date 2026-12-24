# 16. Terraform: 코드로 만드는 인프라

## 이번에 배울 것
- 인프라를 코드로 관리하는 이유 (IaC)
- Terraform의 계획 → 적용 → 삭제 흐름
- 상태 파일과 드리프트

---

## 1. 클릭으로 만든 서버의 문제

클라우드 화면에서 버튼을 눌러 서버를 만들면 처음엔 편합니다. 그런데 6개월 뒤 "똑같은 것을 하나 더"라고 하면
무엇을 눌렀는지 아무도 기억하지 못합니다. **IaC**(Infrastructure as Code)는 서버, 네트워크 같은 인프라를 **코드로 적어** 만드는 방식입니다.

- 똑같이 여러 번 만들 수 있다
- 바뀐 기록이 Git에 남고, 적용 전에 리뷰할 수 있다
- 지울 때도 빠짐없이 지운다 (클라우드에서는 안 지운 자원이 곧 요금입니다)

| 도구 | 주로 하는 일 |
|---|---|
| **Terraform** | 서버·네트워크·DB 같은 **자원을 만들고 지운다** |
| **Ansible** | 이미 있는 서버 **안을 설정한다** (3, 4, 8단계에서 손으로 한 일) |
| Docker Compose | 한 컴퓨터 안의 컨테이너들을 관리한다 |

Terraform은 AWS 같은 클라우드에 많이 쓰지만, 우리는 **돈이 들지 않게** 내 PC의 Docker를 대상으로 연습합니다. 쓰는 방법과 생각은 같습니다.

## 2. 설치

프로그램 파일 하나입니다. 압축을 풀어 명령이 모이는 폴더에 넣습니다. 새 버전은 [공식 설치 안내](https://developer.hashicorp.com/terraform/install)에서 확인하세요.

```text
sudo apt install -y unzip
cd /tmp
curl -LO https://releases.hashicorp.com/terraform/1.17.3/terraform_1.17.3_linux_amd64.zip
unzip terraform_1.17.3_linux_amd64.zip -d terraform-bin
sudo install terraform-bin/terraform /usr/local/bin/
terraform version
```

## 3. 첫 코드

```bash
mkdir -p ~/ops-lab/16/first && cd ~/ops-lab/16/first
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

resource "docker_image" "nginx" {
  name         = "nginx:1.30-alpine"
  keep_locally = true
}

resource "docker_container" "web" {
  name  = "tf-first"
  image = docker_image.nginx.image_id

  ports {
    internal = 80
    external = 8085
  }
}
EOF
terraform init
terraform plan
terraform apply -auto-approve
curl -s http://localhost:8085 | head -n 4
```

| 조각 | 뜻 |
|---|---|
| `provider` | 무엇을 다루나 (Docker, AWS 등). `init`이 내려받는다 |
| `resource "종류" "이름"` | 만들 것 하나 |
| `docker_image.nginx.image_id` | 다른 자원의 값을 가리킴. 이걸로 **순서를 스스로 안다** (이미지 먼저) |
| `~> 4.0` | 4.x는 받되 5.0은 안 받는다 |

연습이라 `-auto-approve`로 바로 적용했습니다. **실무에서는 붙이지 말고** `apply`가 보여 주는 계획을 읽은 뒤 `yes`를 치세요.

## 4. 계획(plan) 읽기

적용 전에 무엇이 바뀌는지 보여 줍니다. Terraform을 쓰는 가장 큰 이유입니다.

| 기호 | 뜻 | 주의 |
|---|---|---|
| `+` | 만든다 | |
| `~` | 고친다 | |
| `-` | 지운다 | ⚠️ |
| `-/+` | **지우고 다시 만든다** | ⚠️⚠️ DB라면 데이터가 사라진다 |

맨 아래 `Plan: 1 to add, 0 to change, 1 to destroy.`의 destroy가 0이 아니면 이유를 알 때까지 적용하지 않습니다.

## 5. 상태 파일과 드리프트

Terraform은 자기가 만든 것을 `terraform.tfstate`에 적어 둡니다. **코드 ↔ 상태 파일 ↔ 실제**를 비교해 할 일을 정합니다.

- **비밀번호가 그대로 들어갈 수 있어 Git에 올리지 않습니다.**
- 팀에서는 공용 저장소(예: 클라우드 스토리지)에 두고 동시에 고치지 못하게 잠급니다.

누군가 코드 밖에서 손으로 바꾸면 코드와 실제가 어긋납니다. 이것을 **드리프트**라고 합니다. 만들어 봅시다.

```bash
docker rm -f tf-first          # 누군가 손으로 지웠다
terraform plan | grep "Plan:"  # Terraform이 알아챈다
terraform apply -auto-approve
docker ps --filter name=tf-first
```

## 6. 변수, 반복, 출력

```text
variable "web_count" {            # 밖에서 바꿀 수 있는 값
  type    = number
  default = 2
}

resource "docker_container" "web" {
  count = var.web_count           # 같은 것을 여러 개
  name  = "web-${count.index}"    # 0, 1, 2 ...
  # ...
}

output "names" {                  # 끝나고 보여 줄 값
  value = docker_container.web[*].name
}
```

`terraform apply -var web_count=3`처럼 값을 바꿉니다.

## 7. 정리

```bash
terraform destroy -auto-approve
docker ps -a --filter name=tf-first
```

`terraform fmt`는 줄 맞춤, `terraform validate`는 문법 검사입니다. CI에 넣기 좋습니다.

---

## 한 줄 요약
인프라를 코드로 적고, plan을 읽고, apply한다. 손으로 바꾸지 않는다.

➡️ [실습과제](lab.md)
