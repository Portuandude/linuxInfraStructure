"""LLM 계층 테스트 — 네트워크 없이 돈다 (CI에서도 무료)."""
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase, override_settings

from automation import prompts
from automation.llm import FakeProvider, LLMError, OllamaProvider, estimate_cost, get_provider
from automation.models import Category, Priority, Team


class FakeProviderTests(SimpleTestCase):
    def triage(self, text):
        return FakeProvider().complete_json(prompts.TRIAGE_SYSTEM, text, prompts.TRIAGE_SCHEMA).data

    def test_data_request_is_automatable(self):
        data = self.triage("제목: 매출 엑셀\n내용: 지난달 렌탈 매출 데이터를 엑셀로 추출해 주세요")
        self.assertEqual(data["category"], "data_request")
        self.assertTrue(data["automatable"])
        self.assertTrue(data["automation_idea"])

    def test_urgent_keyword(self):
        data = self.triage("제목: 결제 오류\n내용: 결제 페이지 에러로 주문이 안 돼요. 긴급")
        self.assertEqual(data["priority"], "urgent")

    def test_unknown_goes_to_other(self):
        data = self.triage("제목: 점심\n내용: 점심 메뉴 추천해 주세요")
        self.assertEqual(data["category"], "other")


class SchemaTests(SimpleTestCase):
    def test_schema_enums_match_model_choices(self):
        """프롬프트 스키마와 DB 선택지가 어긋나면 LLM 결과를 저장할 수 없다."""
        props = prompts.TRIAGE_SCHEMA["properties"]
        self.assertEqual(set(props["category"]["enum"]), set(Category.values))
        self.assertEqual(set(props["priority"]["enum"]), set(Priority.values))
        self.assertEqual(set(props["assigned_team"]["enum"]), set(Team.values))


class CostTests(SimpleTestCase):
    def test_estimate_cost(self):
        # Opus 5.5: 입력 $4, 출력 $20 / 100만 토큰
        self.assertEqual(estimate_cost("claude-opus-5-5", 1_000_000, 0), Decimal("4.0"))
        self.assertEqual(estimate_cost("claude-opus-5-5", 500, 100), Decimal("0.004"))

    def test_local_model_is_free(self):
        self.assertEqual(estimate_cost("qwen2.5:3b", 10_000, 10_000), Decimal("0"))


class ProviderSelectionTests(SimpleTestCase):
    @override_settings(LLM_PROVIDER="fake")
    def test_default_fake(self):
        self.assertIsInstance(get_provider(), FakeProvider)

    def test_unknown_provider(self):
        with self.assertRaises(LLMError):
            get_provider("gpt-who")

    @override_settings(OLLAMA_URL="http://127.0.0.1:9", LLM_TIMEOUT_SECONDS=1)
    def test_ollama_down_raises_llm_error(self):
        with self.assertRaises(LLMError):
            OllamaProvider().complete_json("s", "u", prompts.TRIAGE_SCHEMA)

    def test_ollama_parses_response(self):
        fake_body = (
            b'{"message": {"content": "{\\"category\\": \\"hr\\"}"},'
            b' "prompt_eval_count": 120, "eval_count": 30}'
        )
        resp = mock.MagicMock()
        resp.read.return_value = fake_body
        resp.__enter__.return_value = resp
        with mock.patch("urllib.request.urlopen", return_value=resp):
            result = OllamaProvider().complete_json("s", "u", prompts.TRIAGE_SCHEMA)
        self.assertEqual(result.data, {"category": "hr"})
        self.assertEqual((result.input_tokens, result.output_tokens), (120, 30))


class ClaudeProviderTests(SimpleTestCase):
    """실제 API를 부르지 않고, 우리가 보내는 요청 모양과 응답 처리만 검사한다."""

    def make_response(self, text, stop_reason="end_turn"):
        block = mock.MagicMock(type="text", text=text)
        usage = mock.MagicMock(input_tokens=500, output_tokens=100)
        return mock.MagicMock(content=[block], stop_reason=stop_reason, usage=usage)

    @override_settings(CLAUDE_MODEL="claude-opus-5-5", CLAUDE_EFFORT="low")
    def test_request_shape_and_cost(self):
        from automation.llm import ClaudeProvider

        with mock.patch("anthropic.Anthropic") as client_cls:
            create = client_cls.return_value.beta.messages.create
            create.return_value = self.make_response('{"category": "hr"}')
            result = ClaudeProvider().complete_json("sys", "user", prompts.TRIAGE_SCHEMA)
        kwargs = create.call_args.kwargs
        self.assertEqual(kwargs["model"], "claude-opus-5-5")
        self.assertEqual(kwargs["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(kwargs["output_config"]["effort"], "low")
        self.assertEqual(result.data, {"category": "hr"})
        self.assertEqual(result.est_cost_usd, Decimal("0.004"))

    def test_refusal_raises(self):
        from automation.llm import ClaudeProvider

        with mock.patch("anthropic.Anthropic") as client_cls:
            client_cls.return_value.beta.messages.create.return_value = self.make_response("", "refusal")
            with self.assertRaises(LLMError):
                ClaudeProvider().complete_json("sys", "user", prompts.TRIAGE_SCHEMA)
