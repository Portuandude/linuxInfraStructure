"""
데모 데이터 넣기:  python manage.py seed_demo
관리자 계정(admin / admin1234!)과 실제로 있을 법한 요청 12건을 만들고 AI 분류까지 돌린다.
⚠️ 데모 전용 비밀번호. 운영 환경에서 실행하지 말 것.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from automation import services
from automation.models import WorkRequest

SAMPLES = [
    ("marketing", "지난달 렌탈 매출 엑셀로 뽑아주세요", "월간 회의 자료용으로 작품별 렌탈 매출과 신규 고객 수 데이터가 필요합니다. 매달 요청드리는 건이에요."),
    ("cs", "고객 반납 일정 변경 문의 답변 템플릿", "그림 교체·반납 일정 변경 문의가 하루 10건 넘게 와요. 고객 문의마다 비슷한 답변을 쓰고 있습니다."),
    ("operations", "결제 페이지 오류로 주문이 안 돼요", "오늘 오전부터 결제 페이지에서 에러가 나서 고객 주문이 막혔습니다. 긴급합니다."),
    ("marketing", "메인 배너 이미지 교체", "다음 주 기획전 시작이라 홈페이지 메인 배너 이미지와 문구를 바꿔야 합니다."),
    ("hr", "재직증명서 발급 요청", "은행 제출용 재직증명서가 필요합니다. 입사일 포함해서 부탁드려요."),
    ("finance", "작가 정산 내역 대조", "이번 달 작가 정산 금액과 결제 내역이 맞는지 확인이 필요합니다. 카드 결제 건이 많아요."),
    ("operations", "회의실 모니터 연결 안 됨", "6층 회의실 모니터에 노트북 연결이 안 됩니다."),
    ("cs", "배송 지연 클레임 정리", "배송 지연으로 클레임 들어온 고객 목록을 정리해 주세요. 빨리 필요합니다."),
    ("marketing", "작가 소개 문구 수정", "상세페이지 작가 소개 문구에 오타가 있어서 수정 요청드립니다."),
    ("finance", "법인카드 사용 내역 리포트", "분기별로 팀별 법인카드 사용 통계 보고서가 필요합니다."),
    ("dev", "VPN 계정 발급", "신규 입사자 VPN 계정 발급 부탁드립니다."),
    ("hr", "연차 사용 현황 공유", "팀별 연차 사용 현황을 매달 데이터로 받고 싶어요."),
]


class Command(BaseCommand):
    help = "데모용 관리자 계정과 샘플 업무 요청을 만든다"

    def handle(self, *args, **options):
        User = get_user_model()
        admin, created = User.objects.get_or_create(
            username="admin", defaults={"is_staff": True, "is_superuser": True}
        )
        if created:
            admin.set_password("admin1234!")
            admin.save()
            self.stdout.write("관리자 계정 생성: admin / admin1234!")
        if WorkRequest.objects.exists():
            self.stdout.write("이미 데이터가 있어 샘플 생성은 건너뜁니다.")
            return
        for team, title, body in SAMPLES:
            req = WorkRequest.objects.create(requester=admin, requester_team=team, title=title, body=body)
            run = services.triage_request(req)
            self.stdout.write(f"  {req} ({run.provider}, {run.latency_ms}ms)")
        self.stdout.write(self.style.SUCCESS(f"샘플 {len(SAMPLES)}건 생성 완료"))
