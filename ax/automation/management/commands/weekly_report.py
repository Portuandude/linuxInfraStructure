"""
주간 리포트 봇.

    python manage.py weekly_report            # 화면에 출력
    python manage.py weekly_report --send     # REPORT_WEBHOOK_URL(슬랙 등)로 전송

cron, ECS Scheduled Task, CircleCI scheduled pipeline 등으로 매주 월요일 9시에 돌리면 된다.
"""
import json
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from automation import services


class Command(BaseCommand):
    help = "최근 7일 업무 요청을 요약한 주간 리포트를 만든다"

    def add_arguments(self, parser):
        parser.add_argument("--send", action="store_true", help="웹훅으로 전송")

    def handle(self, *args, **options):
        text = services.report_to_text(services.build_weekly_report())
        self.stdout.write(text)
        if options["send"]:
            if not settings.REPORT_WEBHOOK_URL:
                raise CommandError("REPORT_WEBHOOK_URL 이 설정되지 않았습니다")
            req = urllib.request.Request(
                settings.REPORT_WEBHOOK_URL,
                data=json.dumps({"text": text}).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                self.stdout.write(self.style.SUCCESS(f"전송 완료 (HTTP {resp.status})"))
