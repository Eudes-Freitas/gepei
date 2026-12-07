from django.core.management.base import BaseCommand, CommandError

from core.models import (
    ActivityBlocker,
    ActivityEvidence,
    ActivityRecord,
    ConsolidatedReport,
    CriticalSuccessFactor,
    IndicatorLink,
    PlanArtifact,
    PlanItem,
    QuarterlySectorReport,
    RiskAssessment,
    RiskEvent,
    RiskMaterialization,
    RiskRemediationSubmission,
    RiskAcceptance,
    RiskTreatment,
    SectorReport,
    StrategicAction,
    StrategicTarget,
)


class Command(BaseCommand):
    help = "Confere as contagens das tabelas legadas e consolidadas do GEPEI."

    def handle(self, *args, **options):
        checks = [
            ("atividade", ActivityEvidence.objects.count() + ActivityBlocker.objects.count(), ActivityRecord.objects.count()),
            ("plano", PlanArtifact.objects.count() + StrategicAction.objects.count() + StrategicTarget.objects.count() + CriticalSuccessFactor.objects.count(), PlanItem.objects.count()),
            ("risco", RiskAssessment.objects.count() + RiskTreatment.objects.count() + RiskMaterialization.objects.count() + RiskAcceptance.objects.count() + RiskRemediationSubmission.objects.count(), RiskEvent.objects.count()),
            ("relatório", SectorReport.objects.count() + QuarterlySectorReport.objects.count(), ConsolidatedReport.objects.count()),
        ]
        indicator_links = IndicatorLink.objects.count()
        for name, legacy, consolidated in checks:
            state = "OK" if legacy == consolidated else "DIVERGÊNCIA"
            self.stdout.write(f"{name}: legado={legacy} consolidado={consolidated} [{state}]")
        self.stdout.write(f"vínculos de indicador consolidados: {indicator_links}")
        if any(legacy != consolidated for _, legacy, consolidated in checks):
            raise CommandError("A reconciliação encontrou divergências.")
