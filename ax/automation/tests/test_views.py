from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from automation.models import WorkRequest


class ViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("kim", password="pw-12345678")
        self.client.force_login(self.user)

    def test_login_required(self):
        self.client.logout()
        res = self.client.get(reverse("automation:dashboard"))
        self.assertEqual(res.status_code, 302)
        self.assertIn("/accounts/login/", res["Location"])

    def test_health(self):
        self.client.logout()
        self.assertEqual(self.client.get("/health/").json(), {"status": "ok"})

    def test_create_request_triages(self):
        res = self.client.post(
            reverse("automation:request_create"),
            {"requester_team": "cs", "title": "반납 문의 답변", "body": "고객 반납 문의가 많아요"},
        )
        req = WorkRequest.objects.get()
        self.assertRedirects(res, reverse("automation:request_detail", args=[req.pk]))
        self.assertEqual(req.requester, self.user)
        self.assertEqual(req.category, "customer")

    def test_human_correction_is_tracked(self):
        self.client.post(reverse("automation:request_create"),
                         {"requester_team": "cs", "title": "반납 문의", "body": "고객 반납 문의"})
        req = WorkRequest.objects.get()
        self.client.post(reverse("automation:request_detail", args=[req.pk]),
                         {"category": "other", "priority": req.priority,
                          "assigned_team": req.assigned_team, "status": "in_progress"})
        req.refresh_from_db()
        self.assertTrue(req.human_corrected)

    def test_retriage_ajax(self):
        req = WorkRequest.objects.create(requester_team="hr", title="재직증명서", body="재직증명서 발급")
        data = self.client.post(reverse("automation:request_retriage", args=[req.pk])).json()
        self.assertEqual(data["category"], "인사·총무")
        self.assertEqual(data["run"]["provider"], "fake")

    def test_pages_render(self):
        call_command("seed_demo", stdout=open("/dev/null", "w"))
        for name in ["dashboard", "request_list", "request_create", "weekly_report"]:
            self.assertEqual(self.client.get(reverse(f"automation:{name}")).status_code, 200, name)
        res = self.client.get(reverse("automation:weekly_report") + "?run=1")
        self.assertContains(res, "자동화 제안")
        res = self.client.get(reverse("automation:request_list") + "?category=data_request&q=매출")
        self.assertContains(res, "매출")
