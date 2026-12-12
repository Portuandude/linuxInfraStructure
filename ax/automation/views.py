"""
화면(View).

Django 템플릿으로 HTML을 서버에서 그리고, 필요한 곳만 jQuery로 비동기 호출한다
(프론트·백엔드를 따로 나누지 않는 Django 풀스택 방식).
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import services
from .forms import TriageEditForm, WorkRequestForm
from .models import Category, Priority, Status, Team, WorkRequest


@login_required
def dashboard(request):
    stats = services.dashboard_stats(days=int(request.GET.get("days", 7)))
    recent = WorkRequest.objects.select_related("requester")[:8]
    return render(request, "automation/dashboard.html", {"stats": stats, "recent": recent})


@login_required
def request_list(request):
    qs = WorkRequest.objects.select_related("requester")
    filters = {
        "category": request.GET.get("category", ""),
        "priority": request.GET.get("priority", ""),
        "status": request.GET.get("status", ""),
        "q": request.GET.get("q", "").strip(),
    }
    for key in ("category", "priority", "status"):
        if filters[key]:
            qs = qs.filter(**{key: filters[key]})
    if filters["q"]:
        qs = qs.filter(title__icontains=filters["q"])
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(
        request,
        "automation/request_list.html",
        {
            "page": page,
            "filters": filters,
            "categories": Category.choices,
            "priorities": Priority.choices,
            "statuses": Status.choices,
        },
    )


@login_required
def request_create(request):
    form = WorkRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        work_request = form.save(commit=False)
        work_request.requester = request.user
        work_request.save()
        services.triage_request(work_request)
        messages.success(request, "요청이 접수되었고 AI가 분류했습니다.")
        return redirect("automation:request_detail", pk=work_request.pk)
    return render(request, "automation/request_form.html", {"form": form})


@login_required
def request_detail(request, pk):
    work_request = get_object_or_404(WorkRequest, pk=pk)
    form = TriageEditForm(request.POST or None, instance=work_request)
    if request.method == "POST" and form.is_valid():
        ai_fields = {"category", "priority", "assigned_team"}
        if ai_fields & set(form.changed_data):
            form.instance.human_corrected = True
        form.save()
        messages.success(request, "저장했습니다.")
        return redirect("automation:request_detail", pk=pk)
    return render(
        request,
        "automation/request_detail.html",
        {"req": work_request, "form": form, "runs": work_request.runs.all()[:5]},
    )


@login_required
@require_POST
def request_retriage(request, pk):
    """jQuery에서 호출: AI 재분류 후 결과를 JSON으로 돌려준다."""
    work_request = get_object_or_404(WorkRequest, pk=pk)
    run = services.triage_request(work_request)
    work_request.refresh_from_db()
    return JsonResponse(
        {
            "category": work_request.get_category_display(),
            "priority": work_request.get_priority_display(),
            "assigned_team": work_request.get_assigned_team_display(),
            "summary": work_request.ai_summary,
            "automatable": work_request.automatable,
            "automation_idea": work_request.automation_idea,
            "run": {
                "provider": run.provider,
                "model": run.model,
                "latency_ms": run.latency_ms,
                "used_fallback": run.used_fallback,
                "est_cost_usd": str(run.est_cost_usd),
            },
        }
    )


@login_required
def weekly_report(request):
    report = services.build_weekly_report() if request.GET.get("run") else None
    return render(
        request,
        "automation/report.html",
        {"report": report, "text": services.report_to_text(report) if report else ""},
    )


TEAM_LABELS = dict(Team.choices)
