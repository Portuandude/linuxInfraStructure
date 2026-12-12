"""
데이터 모델.

- WorkRequest   : 직원이 올린 업무 요청 (IT 지원, 데이터 추출, 비품 요청 ...)
- AutomationRun : LLM 자동화가 한 번 실행될 때마다 남기는 기록
                  (어떤 모델로, 몇 ms 걸렸고, 토큰을 얼마나 썼고, 비용이 얼마로 추정되는지)
"""
from django.conf import settings
from django.db import models


class Category(models.TextChoices):
    IT_SUPPORT = "it_support", "IT 지원"
    DATA_REQUEST = "data_request", "데이터 추출·리포트"
    CONTENT = "content", "콘텐츠·홈페이지 수정"
    HR = "hr", "인사·총무"
    FINANCE = "finance", "정산·결제"
    CUSTOMER = "customer", "고객 문의 대응"
    OTHER = "other", "기타"


class Priority(models.TextChoices):
    LOW = "low", "낮음"
    NORMAL = "normal", "보통"
    HIGH = "high", "높음"
    URGENT = "urgent", "긴급"


class Team(models.TextChoices):
    DEV = "dev", "개발팀"
    OPERATIONS = "operations", "운영팀"
    MARKETING = "marketing", "마케팅팀"
    CS = "cs", "CS팀"
    FINANCE = "finance", "재무팀"
    HR = "hr", "인사팀"


class Status(models.TextChoices):
    NEW = "new", "접수"
    TRIAGED = "triaged", "AI 분류 완료"
    IN_PROGRESS = "in_progress", "처리 중"
    DONE = "done", "완료"


class WorkRequest(models.Model):
    # 사람이 입력하는 값
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="work_requests"
    )
    requester_team = models.CharField("요청 팀", max_length=20, choices=Team.choices)
    title = models.CharField("제목", max_length=200)
    body = models.TextField("내용")

    # LLM이 채우는 값 (사람이 관리자 화면에서 고칠 수 있음)
    category = models.CharField("분류", max_length=20, choices=Category.choices, blank=True)
    priority = models.CharField("우선순위", max_length=10, choices=Priority.choices, blank=True)
    assigned_team = models.CharField("담당 팀", max_length=20, choices=Team.choices, blank=True)
    ai_summary = models.CharField("AI 요약", max_length=300, blank=True)
    automatable = models.BooleanField("자동화 후보", default=False)
    automation_idea = models.CharField("자동화 아이디어", max_length=300, blank=True)

    # 사람이 AI 결과를 고쳤는지 → 정확도 측정에 사용
    human_corrected = models.BooleanField("사람이 분류 수정", default=False)

    status = models.CharField("상태", max_length=20, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField("등록일", auto_now_add=True)
    updated_at = models.DateTimeField("수정일", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["category"]),
        ]
        verbose_name = "업무 요청"
        verbose_name_plural = "업무 요청"

    def __str__(self):
        return f"[{self.get_category_display() or '미분류'}] {self.title}"


class AutomationRun(models.Model):
    class Kind(models.TextChoices):
        TRIAGE = "triage", "요청 분류·요약"
        WEEKLY_REPORT = "weekly_report", "주간 리포트"

    kind = models.CharField(max_length=20, choices=Kind.choices)
    work_request = models.ForeignKey(
        WorkRequest, on_delete=models.CASCADE, null=True, blank=True, related_name="runs"
    )
    provider = models.CharField(max_length=20)  # fake / ollama / claude
    model = models.CharField(max_length=60)
    success = models.BooleanField(default=True)
    used_fallback = models.BooleanField(default=False)  # LLM 실패 → 규칙 기반으로 대체했는지
    error = models.CharField(max_length=300, blank=True)
    latency_ms = models.PositiveIntegerField(default=0)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    est_cost_usd = models.DecimalField(max_digits=10, decimal_places=6, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "자동화 실행 기록"
        verbose_name_plural = "자동화 실행 기록"

    def __str__(self):
        return f"{self.kind} via {self.provider}/{self.model} ({self.latency_ms}ms)"
