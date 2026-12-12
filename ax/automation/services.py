"""
업무 로직 (화면·관리자·명령어가 모두 이 함수들을 부른다).

triage_request(): 요청 1건을 LLM으로 분류·요약하고, 실행 기록(AutomationRun)을 남긴다.
  - LLM이 실패하거나 이상한 값을 주면 규칙 기반(FakeProvider)으로 대체 → 서비스는 멈추지 않는다.
build_weekly_report(): 최근 7일 요청 통계 + LLM이 쓴 요약 문장.
"""
import json
import logging
from collections import Counter
from datetime import timedelta

from django.db.models import Avg, Count, Q, Sum
from django.utils import timezone

from . import prompts
from .llm import FakeProvider, LLMError, get_provider
from .models import AutomationRun, Category, Priority, Status, Team, WorkRequest

logger = logging.getLogger(__name__)


def validate_triage(data: dict) -> dict:
    """LLM 출력은 '믿되 검증'한다. 허용되지 않은 값이면 LLMError."""
    if not isinstance(data, dict):
        raise LLMError("응답이 객체가 아님")
    checks = {
        "category": Category.values,
        "priority": Priority.values,
        "assigned_team": Team.values,
    }
    for key, allowed in checks.items():
        if data.get(key) not in allowed:
            raise LLMError(f"{key} 값이 허용 범위 밖: {data.get(key)!r}")
    if not isinstance(data.get("automatable"), bool):
        raise LLMError("automatable 이 bool 이 아님")
    return {
        "category": data["category"],
        "priority": data["priority"],
        "assigned_team": data["assigned_team"],
        "ai_summary": str(data.get("summary", ""))[:300],
        "automatable": data["automatable"],
        "automation_idea": str(data.get("automation_idea", ""))[:300] if data["automatable"] else "",
    }


def _run_triage(provider, work_request):
    result = provider.complete_json(
        prompts.TRIAGE_SYSTEM, prompts.triage_user_message(work_request), prompts.TRIAGE_SCHEMA
    )
    return result, validate_triage(result.data)


def triage_request(work_request: WorkRequest, provider=None) -> AutomationRun:
    provider = provider or get_provider()
    used_fallback, error = False, ""
    try:
        result, fields = _run_triage(provider, work_request)
    except LLMError as exc:
        logger.warning("triage 실패 → 규칙 기반 대체: %s", exc)
        used_fallback, error = True, str(exc)[:300]
        result, fields = _run_triage(FakeProvider(), work_request)

    for key, value in fields.items():
        setattr(work_request, key, value)
    work_request.status = Status.TRIAGED
    work_request.human_corrected = False
    work_request.save()

    return AutomationRun.objects.create(
        kind=AutomationRun.Kind.TRIAGE,
        work_request=work_request,
        provider=provider.name,
        model=getattr(provider, "model", ""),
        success=not used_fallback,
        used_fallback=used_fallback,
        error=error,
        latency_ms=result.latency_ms,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
        est_cost_usd=result.est_cost_usd,
    )


def dashboard_stats(days=7):
    since = timezone.now() - timedelta(days=days)
    reqs = WorkRequest.objects.filter(created_at__gte=since)
    runs = AutomationRun.objects.filter(created_at__gte=since, kind=AutomationRun.Kind.TRIAGE)
    total = reqs.count()
    triaged = reqs.exclude(category="")
    corrected = triaged.filter(human_corrected=True).count()
    run_agg = runs.aggregate(
        avg_latency=Avg("latency_ms"),
        cost=Sum("est_cost_usd"),
        tokens_in=Sum("input_tokens"),
        tokens_out=Sum("output_tokens"),
        fallbacks=Count("id", filter=Q(used_fallback=True)),
    )
    by_category = list(
        triaged.values("category").annotate(n=Count("id"), auto=Count("id", filter=Q(automatable=True)))
        .order_by("-n")
    )
    labels = dict(Category.choices)
    for row in by_category:
        row["label"] = labels.get(row["category"], row["category"])
    automatable = reqs.filter(automatable=True).count()
    return {
        "days": days,
        "total": total,
        "urgent": reqs.filter(priority=Priority.URGENT).count(),
        "open": reqs.exclude(status=Status.DONE).count(),
        "automatable": automatable,
        "automatable_ratio": round(automatable * 100 / total) if total else 0,
        # 정확도(근사): AI가 분류한 것 중 사람이 고치지 않은 비율
        "accuracy": round((triaged.count() - corrected) * 100 / triaged.count()) if triaged.count() else None,
        "runs": runs.count(),
        "avg_latency_ms": round(run_agg["avg_latency"] or 0),
        "est_cost_usd": run_agg["cost"] or 0,
        "tokens_in": run_agg["tokens_in"] or 0,
        "tokens_out": run_agg["tokens_out"] or 0,
        "fallbacks": run_agg["fallbacks"],
        "by_category": by_category,
    }


def build_weekly_report(provider=None):
    provider = provider or get_provider()
    stats = dashboard_stats(days=7)
    since = timezone.now() - timedelta(days=7)
    recent = WorkRequest.objects.filter(created_at__gte=since)[:50]
    ideas = [i for i, _ in Counter(
        r.automation_idea for r in recent if r.automation_idea
    ).most_common(3)]
    llm_stats = {
        "total": stats["total"],
        "urgent": stats["urgent"],
        "automatable": stats["automatable"],
        "automatable_ratio": stats["automatable_ratio"],
        "top_category_label": stats["by_category"][0]["label"] if stats["by_category"] else None,
        "by_category": {row["label"]: row["n"] for row in stats["by_category"]},
        "automation_ideas": ideas,
    }
    lines = "\n".join(f"- [{r.get_category_display()}] {r.ai_summary or r.title}" for r in recent)
    user = f"통계:{json.dumps(llm_stats, ensure_ascii=False)}\n요청 목록:\n{lines}"

    used_fallback = False
    try:
        result = provider.complete_json(prompts.REPORT_SYSTEM, user, prompts.REPORT_SCHEMA)
        narrative = result.data
        if not isinstance(narrative.get("headline"), str):
            raise LLMError("headline 누락")
    except LLMError as exc:
        logger.warning("report 실패 → 규칙 기반 대체: %s", exc)
        used_fallback = True
        result = FakeProvider().complete_json(prompts.REPORT_SYSTEM, user, prompts.REPORT_SCHEMA)
        narrative = result.data

    AutomationRun.objects.create(
        kind=AutomationRun.Kind.WEEKLY_REPORT,
        provider=provider.name,
        model=getattr(provider, "model", ""),
        success=not used_fallback,
        used_fallback=used_fallback,
        latency_ms=result.latency_ms,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
        est_cost_usd=result.est_cost_usd,
    )
    return {"stats": stats, "narrative": narrative}


def report_to_text(report):
    n, s = report["narrative"], report["stats"]
    out = [f"📊 주간 업무 요청 리포트 (최근 {s['days']}일)", n["headline"], ""]
    out += [f"• {h}" for h in n.get("highlights", [])]
    if n.get("automation_suggestions"):
        out += ["", "🤖 자동화 제안"] + [f"• {a}" for a in n["automation_suggestions"]]
    return "\n".join(out)
