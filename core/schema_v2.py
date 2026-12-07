from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render

from .models import Activity, ActivityRecord, ConsolidatedReport, IndicatorLink, PlanItem, RiskEvent


@login_required
def status(request):
    """Endpoint de diagnóstico da camada consolidada, sem alterar as telas legadas."""
    return JsonResponse({
        "schema_v2_enabled": settings.USE_CONSOLIDATED_SCHEMA,
        "tables": {
            "item_plano": PlanItem.objects.count(),
            "registro_atividade": ActivityRecord.objects.count(),
            "vinculo_indicador": IndicatorLink.objects.count(),
            "evento_risco": RiskEvent.objects.count(),
            "relatorio": ConsolidatedReport.objects.count(),
        },
    })


@login_required
def activity_records(request, activity_id):
    """Consulta V2 dos registros unificados de uma atividade."""
    activity = get_object_or_404(Activity, pk=activity_id)
    records = ActivityRecord.objects.filter(activity=activity)
    record_type = request.GET.get("tipo")
    if record_type in {ActivityRecord.RecordType.EVIDENCE, ActivityRecord.RecordType.BLOCKER}:
        records = records.filter(record_type=record_type)
    return JsonResponse({
        "activity_id": activity.pk,
        "activity_title": activity.title,
        "records": [
            {
                "id": record.pk,
                "tipo": record.record_type,
                "titulo": record.title,
                "descricao": record.description,
                "situacao": record.status,
                "criado_em": record.created_at.isoformat(),
            }
            for record in records.order_by("-created_at", "-id")
        ],
    })


@login_required
def activity_follow_up(request, activity_id):
    activity = get_object_or_404(Activity.objects.select_related("action_plan__action"), pk=activity_id)
    records = ActivityRecord.objects.filter(activity=activity).select_related("created_by", "resolution_owner")
    return render(request, "core/activity_follow_up_v2.html", {
        "activity": activity,
        "records": records,
        "evidences": records.filter(record_type=ActivityRecord.RecordType.EVIDENCE),
        "blockers": records.filter(record_type=ActivityRecord.RecordType.BLOCKER),
    })


@login_required
def plan_items(request):
    items = PlanItem.objects.all().order_by("plan_id", "parent_id", "id")
    return JsonResponse({"items": [
        {"id": item.pk, "plano_id": item.plan_id, "pai_id": item.parent_id,
         "tipo": item.kind, "codigo": item.code, "titulo": item.title,
         "situacao": item.status, "progresso": str(item.progress or "0")}
        for item in items
    ]})


@login_required
def plan_items_page(request):
    items = PlanItem.objects.all().order_by("plan_id", "parent_id", "id")
    return render(request, "core/plan_items_v2.html", {"items": items})


@login_required
def indicator_links(request, indicator_id):
    links = IndicatorLink.objects.filter(indicator_id=indicator_id).select_related("plan_item", "organizational_unit")
    return JsonResponse({"indicador_id": indicator_id, "vinculos": [
        {"id": link.pk, "tipo": link.link_kind, "item_plano_id": link.plan_item_id,
         "unidade_id": link.organizational_unit_id}
        for link in links
    ]})


@login_required
def indicator_links_page(request, indicator_id):
    links = IndicatorLink.objects.filter(indicator_id=indicator_id).select_related("plan_item", "organizational_unit")
    return render(request, "core/indicator_links_v2.html", {"indicator_id": indicator_id, "links": links})


@login_required
def risk_events(request, risk_id):
    events = RiskEvent.objects.filter(risk_id=risk_id).order_by("-recorded_at", "-id")
    return JsonResponse({"risco_id": risk_id, "eventos": [
        {"id": event.pk, "tipo": event.event_type, "decisao": event.decision,
         "probabilidade": event.probability, "impacto": event.impact,
         "registrado_em": event.recorded_at.isoformat()}
        for event in events
    ]})


@login_required
def risk_events_page(request, risk_id):
    events = RiskEvent.objects.filter(risk_id=risk_id).order_by("-recorded_at", "-id")
    return render(request, "core/risk_events_v2.html", {"risk_id": risk_id, "events": events})


@login_required
def reports(request):
    reports = ConsolidatedReport.objects.all().order_by("-year", "-quarter", "-id")
    return JsonResponse({"relatorios": [
        {"id": report.pk, "tipo": report.report_type, "situacao": report.status,
         "plano_id": report.plan_id, "unidade_id": report.unit_id,
         "ano": report.year, "trimestre": report.quarter}
        for report in reports
    ]})


@login_required
def reports_page(request):
    reports = ConsolidatedReport.objects.all().order_by("-year", "-quarter", "-id")
    return render(request, "core/reports_v2.html", {"reports": reports})
