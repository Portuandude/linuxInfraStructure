from django.test import TestCase

from automation import services
from automation.llm import BaseProvider, LLMError, LLMResult
from automation.models import AutomationRun, Status, WorkRequest


class BrokenProvider(BaseProvider):
    name, model = "broken", "broken-1"

    def complete_json(self, system, user, schema):
        raise LLMError("timeout")


class WrongValueProvider(BaseProvider):
    """LLM이 스키마 밖의 값을 지어낸 상황."""
    name, model = "wrong", "wrong-1"

    def complete_json(self, system, user, schema):
        return LLMResult(
            data={"category": "삭제해줘", "priority": "normal", "assigned_team": "dev",
                  "summary": "x", "automatable": False, "automation_idea": ""},
            provider=self.name, model=self.model, latency_ms=5,
        )


def make_request(**kw):
    defaults = {"requester_team": "marketing", "title": "매출 엑셀 추출", "body": "지난달 렌탈 매출 데이터 엑셀로 주세요"}
    defaults.update(kw)
    return WorkRequest.objects.create(**defaults)


class TriageTests(TestCase):
    def test_triage_fills_fields_and_logs_run(self):
        req = make_request()
        run = services.triage_request(req)
        req.refresh_from_db()
        self.assertEqual(req.category, "data_request")
        self.assertEqual(req.status, Status.TRIAGED)
        self.assertTrue(req.ai_summary)
        self.assertTrue(run.success)
        self.assertEqual(AutomationRun.objects.count(), 1)

    def test_llm_failure_falls_back_to_rules(self):
        req = make_request()
        run = services.triage_request(req, provider=BrokenProvider())
        req.refresh_from_db()
        self.assertTrue(run.used_fallback)
        self.assertFalse(run.success)
        self.assertEqual(req.category, "data_request")  # 그래도 분류는 된다

    def test_invalid_llm_value_is_rejected(self):
        req = make_request()
        run = services.triage_request(req, provider=WrongValueProvider())
        req.refresh_from_db()
        self.assertTrue(run.used_fallback)
        self.assertIn("category", run.error)
        self.assertNotEqual(req.category, "삭제해줘")


class StatsAndReportTests(TestCase):
    def setUp(self):
        for title, body in [
            ("매출 엑셀", "매출 데이터 추출 부탁"),
            ("결제 오류", "결제 에러로 주문 불가, 긴급"),
            ("모니터 고장", "회의실 모니터 연결 안 됨"),
        ]:
            services.triage_request(make_request(title=title, body=body))

    def test_dashboard_stats(self):
        stats = services.dashboard_stats()
        self.assertEqual(stats["total"], 3)
        self.assertEqual(stats["urgent"], 1)
        self.assertEqual(stats["accuracy"], 100)
        self.assertEqual(stats["runs"], 3)

    def test_accuracy_drops_when_human_corrects(self):
        req = WorkRequest.objects.first()
        req.human_corrected = True
        req.save()
        self.assertEqual(services.dashboard_stats()["accuracy"], 67)

    def test_weekly_report(self):
        report = services.build_weekly_report()
        self.assertIn("3건", report["narrative"]["headline"])
        text = services.report_to_text(report)
        self.assertIn("주간 업무 요청 리포트", text)
        self.assertTrue(AutomationRun.objects.filter(kind="weekly_report").exists())

    def test_weekly_report_survives_llm_failure(self):
        report = services.build_weekly_report(provider=BrokenProvider())
        self.assertTrue(report["narrative"]["headline"])
