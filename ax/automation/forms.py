from django import forms

from .models import WorkRequest


class WorkRequestForm(forms.ModelForm):
    class Meta:
        model = WorkRequest
        fields = ["requester_team", "title", "body"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "예) 지난달 렌탈 매출 엑셀로 뽑아주세요"}),
            "body": forms.Textarea(attrs={"rows": 6, "placeholder": "무엇을, 언제까지, 왜 필요한지 적어 주세요."}),
        }


class TriageEditForm(forms.ModelForm):
    """담당자가 AI 분류 결과를 고치는 폼. 고치면 human_corrected=True (정확도 측정용)."""

    class Meta:
        model = WorkRequest
        fields = ["category", "priority", "assigned_team", "status"]
