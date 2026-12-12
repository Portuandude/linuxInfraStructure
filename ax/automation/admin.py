"""
Django Admin = 별도 개발 없이 얻는 백오피스.
목록 컬럼·필터·검색·일괄 작업(action)만 설정해도 운영팀이 바로 쓸 수 있다.
"""
from django.contrib import admin, messages

from . import services
from .models import AutomationRun, WorkRequest


class AutomationRunInline(admin.TabularInline):
    model = AutomationRun
    extra = 0
    can_delete = False
    readonly_fields = ["kind", "provider", "model", "success", "used_fallback", "latency_ms",
                       "input_tokens", "output_tokens", "est_cost_usd", "created_at"]
    exclude = ["error"]


@admin.register(WorkRequest)
class WorkRequestAdmin(admin.ModelAdmin):
    list_display = ["id", "title", "requester_team", "category", "priority", "assigned_team",
                    "automatable", "human_corrected", "status", "created_at"]
    list_filter = ["status", "category", "priority", "assigned_team", "automatable", "human_corrected"]
    search_fields = ["title", "body", "ai_summary"]
    list_editable = ["status"]
    date_hierarchy = "created_at"
    inlines = [AutomationRunInline]
    actions = ["retriage"]

    @admin.action(description="선택한 요청을 AI로 다시 분류")
    def retriage(self, request, queryset):
        for work_request in queryset:
            services.triage_request(work_request)
        self.message_user(request, f"{queryset.count()}건 재분류 완료", messages.SUCCESS)


@admin.register(AutomationRun)
class AutomationRunAdmin(admin.ModelAdmin):
    list_display = ["id", "kind", "provider", "model", "success", "used_fallback",
                    "latency_ms", "input_tokens", "output_tokens", "est_cost_usd", "created_at"]
    list_filter = ["kind", "provider", "success", "used_fallback"]
