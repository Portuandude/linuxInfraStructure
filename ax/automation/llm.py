"""
LLM 공급자(Provider) 추상화.

핵심 아이디어: 화면·서비스 코드는 "어떤 LLM인지" 몰라도 되게 한다.
    provider = get_provider()
    result = provider.complete_json(system, user, schema)

공급자를 바꾸려면 환경변수 LLM_PROVIDER만 바꾸면 된다.
- FakeProvider   : 키워드 규칙. 네트워크·비용 없이 항상 같은 결과 → 테스트·CI·LLM 장애 시 대체용
- OllamaProvider : 로컬 모델. 무료, 사내 데이터가 밖으로 나가지 않음
- ClaudeProvider : Anthropic Claude API. 품질 최상, 유료 (토큰 단위 과금)
"""
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from decimal import Decimal

from django.conf import settings


class LLMError(Exception):
    """LLM 호출이 실패했거나, 응답이 약속한 형식(JSON 스키마)이 아닐 때."""


@dataclass
class LLMResult:
    data: dict
    provider: str
    model: str
    latency_ms: int
    input_tokens: int = 0
    output_tokens: int = 0
    est_cost_usd: Decimal = Decimal("0")


def estimate_cost(model, input_tokens, output_tokens):
    """단가표(settings.LLM_PRICE_PER_MTOK)로 비용을 '추정'한다. 로컬 모델은 0원."""
    price = settings.LLM_PRICE_PER_MTOK.get(model)
    if not price:
        return Decimal("0")
    in_price, out_price = price
    cost = (input_tokens * in_price + output_tokens * out_price) / 1_000_000
    return Decimal(str(round(cost, 6)))


class BaseProvider:
    name = "base"
    model = ""

    def complete_json(self, system: str, user: str, schema: dict) -> LLMResult:
        raise NotImplementedError


# ---------------------------------------------------------------------------
# 1) 규칙 기반 (가짜 LLM)
# ---------------------------------------------------------------------------
KEYWORD_RULES = [
    # (키워드들, 분류, 담당 팀, 자동화 후보 여부, 자동화 아이디어)
    (("엑셀", "추출", "통계", "리포트", "보고서", "매출", "데이터"), "data_request", "dev", True,
     "정기 데이터 추출을 SQL + 스케줄러로 자동 생성해 메일/슬랙으로 발송"),
    (("배너", "홈페이지", "상세페이지", "문구", "이미지", "작가 소개"), "content", "dev", True,
     "백오피스에서 담당자가 직접 수정할 수 있는 관리 화면 추가"),
    (("비밀번호", "로그인", "계정", "노트북", "모니터", "프린터", "와이파이", "vpn"), "it_support", "operations", False, ""),
    (("휴가", "연차", "입사", "퇴사", "증명서", "채용"), "hr", "hr", True,
     "증명서 발급 요청을 양식 + 자동 PDF 생성으로 처리"),
    (("정산", "환불", "세금계산서", "결제", "입금", "카드"), "finance", "finance", True,
     "결제 내역과 정산표를 자동 대조해 차이만 알림"),
    (("고객", "문의", "클레임", "배송", "렌탈", "반납", "교체"), "customer", "cs", True,
     "자주 묻는 문의에 LLM 답변 초안을 만들어 CS 담당자가 검토 후 발송"),
]
URGENT_WORDS = ("긴급", "급함", "장애", "안 돼요", "안돼요", "오류", "에러", "당장", "오늘까지")
HIGH_WORDS = ("빨리", "내일까지", "중요", "대표님")


class FakeProvider(BaseProvider):
    name = "fake"
    model = "keyword-rules-v1"

    def complete_json(self, system, user, schema):
        if "headline" in schema.get("properties", {}):
            return self._report(user)
        start = time.perf_counter()
        text = user.lower()
        category, team, automatable, idea = "other", "operations", False, ""
        best = 0
        for words, cat, tm, auto, auto_idea in KEYWORD_RULES:
            hits = sum(1 for w in words if w in text)
            if hits > best:
                best, category, team, automatable, idea = hits, cat, tm, auto, auto_idea
        if any(w in text for w in URGENT_WORDS):
            priority = "urgent"
        elif any(w in text for w in HIGH_WORDS):
            priority = "high"
        else:
            priority = "normal"
        # 요약: 본문 첫 문장을 80자로 자른다 (진짜 LLM이라면 의미 요약을 해 줌)
        body = user.split("내용:", 1)[-1].strip()
        first = body.replace("\n", " ").split(". ")[0]
        summary = first[:80] + ("…" if len(first) > 80 else "")
        data = {
            "category": category,
            "priority": priority,
            "assigned_team": team,
            "summary": summary or "요약 없음",
            "automatable": automatable,
            "automation_idea": idea,
        }
        latency = int((time.perf_counter() - start) * 1000)
        return LLMResult(data=data, provider=self.name, model=self.model, latency_ms=latency)


    def _report(self, user):
        """주간 리포트: 통계(JSON)를 문장으로 옮기기만 한다."""
        stats = json.loads(user.split("통계:", 1)[1].split("\n요청 목록:", 1)[0])
        top = stats.get("top_category_label") or "없음"
        data = {
            "headline": f"이번 주 요청 {stats['total']}건, 가장 많은 분류는 '{top}'",
            "highlights": [
                f"긴급 요청 {stats['urgent']}건",
                f"자동화 후보 {stats['automatable']}건 ({stats['automatable_ratio']}%)",
            ],
            "automation_suggestions": stats.get("automation_ideas", [])[:3],
        }
        return LLMResult(data=data, provider=self.name, model=self.model, latency_ms=0)


# ---------------------------------------------------------------------------
# 2) Ollama (로컬 모델)
# ---------------------------------------------------------------------------
class OllamaProvider(BaseProvider):
    name = "ollama"

    def __init__(self):
        self.model = settings.OLLAMA_MODEL
        self.url = settings.OLLAMA_URL.rstrip("/") + "/api/chat"

    def complete_json(self, system, user, schema):
        payload = {
            "model": self.model,
            "stream": False,
            "format": schema,  # Ollama는 JSON 스키마를 주면 그 형식으로만 답한다
            "options": {"temperature": 0},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        req = urllib.request.Request(
            self.url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
        )
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=settings.LLM_TIMEOUT_SECONDS) as resp:
                body = json.loads(resp.read())
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise LLMError(f"Ollama 호출 실패: {exc}") from exc
        latency = int((time.perf_counter() - start) * 1000)
        try:
            data = json.loads(body["message"]["content"])
        except (KeyError, json.JSONDecodeError) as exc:
            raise LLMError("Ollama 응답이 JSON이 아님") from exc
        return LLMResult(
            data=data,
            provider=self.name,
            model=self.model,
            latency_ms=latency,
            input_tokens=body.get("prompt_eval_count", 0),
            output_tokens=body.get("eval_count", 0),
        )


# ---------------------------------------------------------------------------
# 3) Claude API
# ---------------------------------------------------------------------------
class ClaudeProvider(BaseProvider):
    name = "claude"

    def __init__(self):
        import anthropic  # 선택 의존성: claude를 쓸 때만 import

        self.anthropic = anthropic
        self.model = settings.CLAUDE_MODEL
        # 키는 ANTHROPIC_API_KEY 환경변수(또는 `ant auth login`)에서 자동으로 읽는다.
        self.client = anthropic.Anthropic(timeout=settings.LLM_TIMEOUT_SECONDS)

    def complete_json(self, system, user, schema):
        start = time.perf_counter()
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=1024,
                system=system,
                messages=[{"role": "user", "content": user}],
                # 구조화 출력: 응답이 반드시 이 JSON 스키마를 따르게 강제
                output_config={
                    "effort": settings.CLAUDE_EFFORT,
                    "format": {"type": "json_schema", "schema": schema},
                },
                # 안전 정책으로 거절되면 서버가 다른 모델로 한 번 더 시도
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except self.anthropic.RateLimitError as exc:
            raise LLMError("Claude 호출 한도 초과(429)") from exc
        except self.anthropic.APIStatusError as exc:
            raise LLMError(f"Claude API 오류 {exc.status_code}") from exc
        except self.anthropic.APIConnectionError as exc:
            raise LLMError("Claude API 연결 실패") from exc
        latency = int((time.perf_counter() - start) * 1000)

        if response.stop_reason == "refusal":
            raise LLMError("Claude가 요청을 거절함")
        text = next((b.text for b in response.content if b.type == "text"), "")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise LLMError("Claude 응답이 JSON이 아님") from exc
        usage = response.usage
        return LLMResult(
            data=data,
            provider=self.name,
            model=self.model,
            latency_ms=latency,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            est_cost_usd=estimate_cost(self.model, usage.input_tokens, usage.output_tokens),
        )


PROVIDERS = {"fake": FakeProvider, "ollama": OllamaProvider, "claude": ClaudeProvider}


def get_provider(name=None) -> BaseProvider:
    name = name or settings.LLM_PROVIDER
    try:
        return PROVIDERS[name]()
    except KeyError as exc:
        raise LLMError(f"알 수 없는 LLM_PROVIDER: {name}") from exc
