from calendar import monthrange
from datetime import date

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Organization(models.Model):
    name = models.CharField(max_length=180)
    acronym = models.CharField(max_length=30, blank=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.acronym or self.name


class OrganizationalUnit(models.Model):
    class UnitType(models.TextChoices):
        ORGAN = "ORGAO", "Órgão"
        UNIT = "UNIDADE", "Unidade"
        SECTOR = "SETOR", "Setor"

    organization = models.ForeignKey(Organization, on_delete=models.PROTECT)
    exclusive_plan = models.ForeignKey("Plan", null=True, blank=True, on_delete=models.PROTECT, related_name="exclusive_units")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT)
    name = models.CharField(max_length=180)
    acronym = models.CharField(max_length=30, blank=True)
    unit_type = models.CharField(max_length=10, choices=UnitType.choices)

    def __str__(self):
        return self.acronym or self.name


class UserProfile(models.Model):
    """Dados do usuário no GEPEI além do cadastro padrão: o setor a que pertence."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    unit = models.ForeignKey(
        OrganizationalUnit,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="members",
    )

    class Meta:
        permissions = [("view_other_units", "Consultar outras unidades (somente leitura)")]

    def __str__(self):
        return f"{self.user} · {self.unit or 'sem setor'}"


class Plan(models.Model):
    class PlanType(models.TextChoices):
        PEI = "PEI", "PEI"
        PESP = "PESP", "PESP"
        PPA = "PPA", "PPA"
        OTHER = "OUTRO", "Outro"

    name = models.CharField(max_length=180)
    acronym = models.CharField(max_length=30)
    plan_type = models.CharField(max_length=10, choices=PlanType.choices)
    access_groups = models.ManyToManyField("auth.Group", blank=True, related_name="accessible_plans")
    start_date = models.DateField()
    end_date = models.DateField()
    active = models.BooleanField(default=True)

    @property
    def strategy_artifact_type(self):
        if self.plan_type == self.PlanType.PESP:
            return PlanArtifact.ArtifactType.ACTION
        return PlanArtifact.ArtifactType.OBJECTIVE

    def __str__(self):
        return self.acronym


class PlanArtifact(models.Model):
    class ArtifactType(models.TextChoices):
        DIMENSION = "DIMENSAO", "Dimensão BSC"
        AXIS = "EIXO", "Eixo Estratégico"
        OBJECTIVE = "OBJETIVO", "Objetivo Estratégico"
        PROJECT = "PROJETO", "Projeto Estratégico"
        ACTION = "ACAO", "Ação Estratégica"
        REFERENCE = "REFERENCIA", "Referência normativa"

    plan = models.ForeignKey(Plan, on_delete=models.CASCADE, related_name="artifacts")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE)
    artifact_type = models.CharField(max_length=12, choices=ArtifactType.choices)
    code = models.CharField(max_length=30, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.code} {self.title}".strip()


STRATEGY_ARTIFACT_TYPES = (PlanArtifact.ArtifactType.OBJECTIVE, PlanArtifact.ArtifactType.ACTION)


class StrategicAction(models.Model):
    class Status(models.TextChoices):
        NOT_STARTED = "NAO_INICIADA", "Não iniciada"
        IN_PROGRESS = "EM_ANDAMENTO", "Em andamento"
        COMPLETED = "CONCLUIDA", "Concluída"
        DELAYED = "ATRASADA", "Atrasada"
        BLOCKED = "BLOQUEADA", "Bloqueada"
        SUSPENDED = "SUSPENSA", "Suspensa"

    artifact = models.ForeignKey(PlanArtifact, on_delete=models.PROTECT, related_name="actions")
    coordinating_unit = models.ForeignKey(OrganizationalUnit, on_delete=models.PROTECT)
    code = models.CharField(max_length=30)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    due_date = models.DateField(
        null=True,
        blank=True,
        help_text="Preenchido no cronograma operacional; não é inferido da vigência do PEI.",
    )
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.NOT_STARTED)
    progress = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    funding_sources = models.CharField(max_length=255, blank=True)
    alineas = models.JSONField(default=dict, blank=True)
    is_execution_item = models.BooleanField(default=True)
    participating_units = models.ManyToManyField(OrganizationalUnit, related_name="participating_actions", blank=True)
    related_objectives = models.ManyToManyField(PlanArtifact, blank=True, related_name="related_actions")

    def __str__(self):
        return f"{self.code} — {self.title}"

    @property
    def can_materialize_risks(self):
        return self.status == self.Status.IN_PROGRESS and ActionPlan.objects.filter(action_id=self.pk).exists()


class PlanItem(models.Model):
    """Estrutura consolidada de artefatos, ações, metas e fatores críticos."""

    plan = models.ForeignKey(Plan, on_delete=models.CASCADE, related_name="items")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    kind = models.CharField(max_length=30)
    code = models.CharField(max_length=30, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=30, blank=True)
    progress = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    coordinating_unit = models.ForeignKey(
        "OrganizationalUnit", null=True, blank=True, on_delete=models.PROTECT, related_name="plan_items"
    )
    due_date = models.DateField(null=True, blank=True)
    target_value = models.CharField(max_length=120, blank=True)
    unit_of_measure = models.CharField(max_length=80, blank=True)
    reference_period = models.CharField(max_length=120, blank=True)
    funding_sources = models.TextField(blank=True)
    source_model = models.CharField(max_length=50)
    source_id = models.PositiveBigIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["source_model", "source_id"], name="unique_plan_item_source")]
        indexes = [models.Index(fields=["plan", "kind"])]
        db_table = "item_plano"


class ActionPlan(models.Model):
    action = models.OneToOneField(StrategicAction, on_delete=models.CASCADE, related_name="action_plan")
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class Activity(models.Model):
    PAUSED = "PAUSADA"

    class FundingSource(models.TextChoices):
        FAF = "FAF", "Fundo a Fundo (FaF)"
        CODE_0500 = "0500", "Fonte 0500"
        AGREEMENT = "CONVENIO", "Convênio"
        OTHER = "OUTRA", "Outra"

    action_plan = models.ForeignKey(ActionPlan, on_delete=models.CASCADE, related_name="activities")
    executor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="assigned_activities")
    execution_unit = models.ForeignKey(
        OrganizationalUnit, null=True, blank=True, on_delete=models.PROTECT, related_name="execution_activities",
        verbose_name="Setor responsável pela atividade",
    )
    indicator = models.ForeignKey(
        "Indicator", null=True, blank=True, on_delete=models.SET_NULL, related_name="associated_activities",
        verbose_name="Indicador associado",
    )
    related_indicators = models.ManyToManyField(
        "Indicator", blank=True, related_name="related_activities",
        verbose_name="Indicadores relacionados de outros planos",
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    position = models.PositiveIntegerField(default=0)
    weight = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(100)])
    progress = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    blocker_checked = models.BooleanField(default=False)
    risk_checked = models.BooleanField(default=False)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=15, choices=[*StrategicAction.Status.choices, ("PAUSADA", "Pausada")], default=StrategicAction.Status.NOT_STARTED)
    expected_delivery = models.CharField(max_length=255, blank=True)
    requires_financial_resource = models.BooleanField(default=False)
    planned_cost = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    disbursed_cost = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    funding_source = models.CharField(max_length=12, choices=FundingSource.choices, blank=True)
    funding_source_other = models.CharField(max_length=160, blank=True)
    financial_responsible_unit = models.ForeignKey(
        OrganizationalUnit,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="financially_monitored_activities",
    )
    financial_reference = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["position", "start_date", "end_date", "id"]
        constraints = [models.CheckConstraint(condition=models.Q(weight__range=(1, 100)), name="activity_weight_range")]

    def save(self, *args, **kwargs):
        if self.pk and self.blockers.filter(status__in=["ABERTO", "EM_TRATAMENTO"]).exists():
            self.status = self.PAUSED
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"status"}
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class ActivityEvidence(models.Model):
    class EvidenceType(models.TextChoices):
        ATTACHMENT = "ANEXO", "Documento"
        LINK = "LINK", "Link"
        PHOTO = "FOTO", "Imagem"
        SEI = "SEI", "Referência ao SEI"
        OTHER = "OUTRA", "Outra"

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="evidences")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    title = models.CharField(max_length=255)
    evidence_type = models.CharField(max_length=10, choices=EvidenceType.choices)
    description = models.TextField(blank=True)
    reference = models.CharField(max_length=255, blank=True)
    url = models.URLField(blank=True)
    attachment = models.FileField(upload_to="activity_evidences/%Y/%m/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        ActivityRecord.objects.get_or_create(
            activity_id=self.activity_id,
            record_type=ActivityRecord.RecordType.EVIDENCE,
            title=self.title,
            created_by_id=self.created_by_id,
            defaults={
                "description": self.description,
                "evidence_type": self.evidence_type,
                "reference": self.reference,
                "url": self.url,
                "attachment": self.attachment.name,
            },
        )

    def __str__(self):
        return self.title


class ActivityBlocker(models.Model):
    class Status(models.TextChoices):
        OPEN = "ABERTO", "Aberto"
        IN_TREATMENT = "EM_TRATAMENTO", "Em tratamento"
        PARTIALLY_RESOLVED = "PARCIAL", "Parcialmente resolvido"
        RESOLVED = "RESOLVIDO", "Resolvido"

    class ExternalOwnerType(models.TextChoices):
        ORGAN = "ORGAO", "Ator externo ao órgão"
        SECTOR = "SETOR", "Ator externo ao setor"

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="blockers")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reported_activity_blockers",
    )
    resolution_owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="assigned_activity_blockers",
    )
    external_owner_type = models.CharField(max_length=5, choices=ExternalOwnerType.choices, blank=True)
    description = models.TextField()
    blocked_on = models.DateField(blank=True, default=timezone.localdate, verbose_name="Data do bloqueio")
    expected_resolution_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    resolution_note = models.TextField(blank=True)
    evidence_attachment = models.FileField(upload_to="activity_blocker_evidences/%Y/%m/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["status", "expected_resolution_date", "-created_at"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        ActivityRecord.objects.get_or_create(
            activity_id=self.activity_id,
            record_type=ActivityRecord.RecordType.BLOCKER,
            title="Bloqueio",
            description=self.description,
            created_by_id=self.created_by_id,
            defaults={
                "status": self.status,
                "expected_resolution_date": self.expected_resolution_date,
                "resolution_note": self.resolution_note,
                "resolution_owner_id": self.resolution_owner_id,
                "external_owner_type": self.external_owner_type,
                "blocked_on": self.blocked_on,
            },
        )

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        activity = self.activity
        if activity.blockers.filter(status__in=[self.Status.OPEN, self.Status.IN_TREATMENT]).exists():
            activity.status = Activity.PAUSED
        elif activity.status == Activity.PAUSED:
            activity.status = (
                StrategicAction.Status.COMPLETED if activity.progress >= 100
                else StrategicAction.Status.IN_PROGRESS if activity.progress > 0
                else StrategicAction.Status.NOT_STARTED
            )
        activity.save(update_fields=["status"])

    def __str__(self):
        return self.description[:80]

    @property
    def resolution_owner_label(self):
        if self.external_owner_type:
            return self.get_external_owner_type_display()
        if self.resolution_owner:
            return self.resolution_owner.get_full_name() or self.resolution_owner.username
        return "A definir"


class ActivityRecord(models.Model):
    """Registro unificado de evidência ou bloqueio associado a uma atividade.

    A tabela antiga permanece durante a transição para permitir validação e
    rollback da migração dos dados.
    """

    class RecordType(models.TextChoices):
        EVIDENCE = "EVIDENCIA", "Evidência"
        BLOCKER = "BLOQUEIO", "Bloqueio"

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="records")
    record_type = models.CharField(max_length=10, choices=RecordType.choices)
    title = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=16, blank=True)
    expected_resolution_date = models.DateField(null=True, blank=True)
    resolution_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="activity_records",
    )
    resolution_owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="assigned_activity_records",
    )
    external_owner_type = models.CharField(max_length=5, blank=True)
    blocked_on = models.DateField(null=True, blank=True)
    evidence_type = models.CharField(max_length=10, blank=True)
    reference = models.CharField(max_length=255, blank=True)
    url = models.URLField(blank=True)
    attachment = models.FileField(upload_to="activity_records/%Y/%m/", blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["activity", "record_type"])]
        db_table = "registro_atividade"


class StrategicTarget(models.Model):
    """Meta vinculada a objetivo, projeto ou ação estratégica."""

    artifact = models.ForeignKey(
        PlanArtifact,
        on_delete=models.PROTECT,
        related_name="targets",
    )
    action = models.ForeignKey(
        StrategicAction,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="targets",
    )
    code = models.CharField(max_length=30, blank=True)
    description = models.TextField()
    target_value = models.CharField(max_length=120, blank=True)
    unit_of_measure = models.CharField(max_length=80, blank=True)
    reference_period = models.CharField(max_length=120, blank=True)

    def __str__(self):
        return self.code or self.description[:60]


class Indicator(models.Model):
    class Direction(models.TextChoices):
        HIGHER_IS_BETTER = "MAIOR_MELHOR", "Maior é melhor"
        LOWER_IS_BETTER = "MENOR_MELHOR", "Menor é melhor"
        RANGE = "FAIXA", "Faixa esperada"

    class Frequency(models.TextChoices):
        MONTHLY = "MENSAL", "Mensal"
        BIMONTHLY = "BIMESTRAL", "Bimestral"
        QUARTERLY = "TRIMESTRAL", "Trimestral"
        FOUR_MONTHLY = "QUADRIMESTRAL", "Quadrimestral"
        SEMIANNUAL = "SEMESTRAL", "Semestral"
        ANNUAL = "ANUAL", "Anual"
        BIENNIAL = "BIENAL", "Bienal"
        OTHER = "OUTRA", "Outra"

    class IndicatorType(models.TextChoices):
        EFFORT = "ESFORCO", "Esforço"
        RESULT = "RESULTADO", "Resultado"

    code = models.CharField(max_length=30, blank=True)
    name = models.CharField(max_length=255)
    indicator_type = models.CharField(max_length=10, choices=IndicatorType.choices, blank=True)
    description = models.TextField(blank=True)
    formula = models.TextField(blank=True)
    unit_of_measure = models.CharField(max_length=80, blank=True)
    data_source = models.CharField(max_length=255, blank=True)
    frequency = models.CharField(max_length=16, choices=Frequency.choices, default=Frequency.ANNUAL)
    direction = models.CharField(max_length=16, choices=Direction.choices, default=Direction.HIGHER_IS_BETTER)
    baseline = models.CharField(max_length=120, blank=True)
    responsible_unit = models.ForeignKey(
        OrganizationalUnit,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="indicators",
    )
    reference_parameters = models.JSONField(default=dict, blank=True)
    responsible_units = models.ManyToManyField(OrganizationalUnit, blank=True, related_name="shared_indicators")
    artifacts = models.ManyToManyField(PlanArtifact, related_name="indicators", blank=True)
    targets = models.ManyToManyField(StrategicTarget, related_name="indicators", blank=True)

    @property
    def measurement_direction_label(self):
        if not self.reference_parameters:
            return self.get_direction_display()
        parameters = self.reference_parameters
        if parameters["mode"] == "threshold":
            return "Patamar mínimo anual (projeção documental)"
        from decimal import Decimal
        base = Decimal(parameters["baseline_value"] or "0")
        return ("Menor" if Decimal(parameters["final_value"]) < base else "Maior") + " é melhor (projeção documental)"

    @property
    def measurement_unit(self):
        return self.reference_parameters.get("unit") or self.unit_of_measure

    @property
    def responsible_unit_ids(self):
        ids = {unit.pk for unit in self.responsible_units.all()}
        if self.responsible_unit_id:
            ids.add(self.responsible_unit_id)
        return ids

    @property
    def responsible_units_label(self):
        units = {unit.pk: unit for unit in self.responsible_units.all()}
        if self.responsible_unit_id:
            units[self.responsible_unit_id] = self.responsible_unit
        return ", ".join(sorted(unit.acronym or unit.name for unit in units.values())) or "A definir"

    def __str__(self):
        return f"{self.code} — {self.name}".strip(" —")


class IndicatorLink(models.Model):
    """Relação consolidada entre indicador, item de plano e unidade."""

    indicator = models.ForeignKey(Indicator, on_delete=models.CASCADE, related_name="links")
    plan_item = models.ForeignKey("PlanItem", null=True, blank=True, on_delete=models.CASCADE, related_name="indicator_links")
    organizational_unit = models.ForeignKey(
        OrganizationalUnit, null=True, blank=True, on_delete=models.PROTECT, related_name="indicator_links"
    )
    link_kind = models.CharField(max_length=30)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["indicator", "plan_item", "organizational_unit", "link_kind"],
            name="unique_indicator_link",
        )]
        db_table = "vinculo_indicador"


class IndicatorMeasurement(models.Model):
    indicator = models.ForeignKey(Indicator, on_delete=models.CASCADE, related_name="measurements")
    activities = models.ManyToManyField("Activity", blank=True, related_name="indicator_measurements")
    description = models.CharField(max_length=255, blank=True)
    reference_period = models.CharField(max_length=120)
    baseline_value = models.CharField(max_length=120, blank=True)
    baseline_date = models.DateField(null=True, blank=True)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    measured_value = models.CharField(max_length=120)
    expected_value = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Meta prevista especificamente para o período desta aferição.",
    )
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    measured_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="performed_measurements",
    )
    measured_unit = models.ForeignKey(
        OrganizationalUnit,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="performed_measurements",
    )
    source_reference = models.CharField(max_length=255, blank=True)
    evidence_attachment = models.FileField(upload_to="indicator_measurements/%Y/%m/", blank=True)
    note = models.TextField(blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recorded_at"]

    @property
    def measurement_date(self):
        return self.period_end or self.period_start

    @property
    def quarter(self):
        when = self.measurement_date
        return (when.month - 1) // 3 + 1 if when else None

    @property
    def quarter_end(self):
        when = self.measurement_date
        if when:
            month = self.quarter * 3
            return date(when.year, month, monthrange(when.year, month)[1])
        return None

    @property
    def quarter_label(self):
        when = self.measurement_date
        return f"{self.quarter}º trimestre de {when.year}" if when else ""

    @property
    def period_label(self):
        if self.period_start and self.period_end:
            return f"{self.period_start:%d/%m/%Y} a {self.period_end:%d/%m/%Y}"
        return self.reference_period

    @property
    def responsible_name(self):
        """Quem realizou a aferição; nas aferições antigas, quem a registrou."""
        user = self.measured_by or self.recorded_by
        return user.get_full_name() or user.first_name or user.last_name or "Responsável não informado"

    @property
    def responsible_unit_label(self):
        unit = self.measured_unit
        return (unit.acronym or unit.name) if unit else ""


class CriticalSuccessFactor(models.Model):
    artifact = models.ForeignKey(
        PlanArtifact,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="critical_success_factors",
    )
    action = models.ForeignKey(
        StrategicAction,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="critical_success_factors",
    )
    description = models.TextField()

    def __str__(self):
        return self.description[:60]


class ReportCycle(models.Model):
    class Status(models.TextChoices):
        OPEN = "ABERTO", "Aberto para preenchimento"
        CONSOLIDATING = "EM_CONSOLIDACAO", "Em consolidação"
        CLOSED = "ENCERRADO", "Encerrado"

    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="report_cycles")
    name = models.CharField(max_length=180)
    period_start = models.DateField()
    period_end = models.DateField()
    due_date = models.DateField()
    participating_units = models.ManyToManyField(OrganizationalUnit, related_name="report_cycles")
    status = models.CharField(max_length=18, choices=Status.choices, default=Status.OPEN)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_report_cycles")
    created_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-period_end", "-id"]

    def __str__(self):
        return self.name


class SectorReport(models.Model):
    class Status(models.TextChoices):
        DRAFT = "RASCUNHO", "Rascunho"
        SUBMITTED = "ENVIADO", "Enviado para validação"
        RETURNED = "DEVOLVIDO", "Devolvido para correção"
        APPROVED = "APROVADO", "Aprovado"
        CONSOLIDATED = "CONSOLIDADO", "Consolidado"

    cycle = models.ForeignKey(ReportCycle, on_delete=models.CASCADE, related_name="sector_reports")
    unit = models.ForeignKey(OrganizationalUnit, on_delete=models.PROTECT, related_name="sector_reports")
    prepared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="prepared_sector_reports",
    )
    validator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="assigned_sector_reports",
    )
    status = models.CharField(max_length=14, choices=Status.choices, default=Status.DRAFT)
    executive_summary = models.TextField(blank=True)
    complements = models.TextField(blank=True)
    next_steps = models.TextField(blank=True)
    management_decision_needed = models.TextField(blank=True)
    validator_comment = models.TextField(blank=True)
    resubmission_due_date = models.DateField(null=True, blank=True)
    snapshot = models.JSONField(default=dict, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    validated_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["cycle", "unit"], name="unique_report_per_cycle_unit")]
        ordering = ["unit__name"]

    def __str__(self):
        return f"{self.cycle} · {self.unit}"


class Risk(models.Model):
    class Status(models.TextChoices):
        IDENTIFIED = "IDENTIFICADO", "Identificado"
        IN_TREATMENT = "EM_TRATAMENTO", "Em tratamento"
        MONITORING = "MONITORAMENTO", "Em monitoramento"
        NOT_MATERIALIZED = "NAO_MATERIALIZADO", "Não materializado"
        MATERIALIZED = "MATERIALIZADO", "Materializado"

    class OccurrenceTiming(models.TextChoices):
        ANY_TIME = "QUALQUER_MOMENTO", "Pode ocorrer a qualquer momento"
        EXPOSURE_WINDOW = "PERIODO", "Durante um período de exposição"
        DATE_OR_MILESTONE = "DATA_MARCO", "Em uma data ou marco provável"
        UNKNOWN = "INDETERMINADO", "Não é possível estimar o momento"

    action = models.ForeignKey(StrategicAction, on_delete=models.CASCADE, related_name="risks")
    activity = models.ForeignKey(Activity, null=True, blank=True, on_delete=models.SET_NULL, related_name="risks")
    target = models.ForeignKey("StrategicTarget", null=True, blank=True, on_delete=models.SET_NULL, related_name="risks")
    is_unforeseen = models.BooleanField("Risco não previsto", default=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    title = models.CharField(max_length=255)
    cause = models.TextField()
    probability = models.PositiveSmallIntegerField()
    impact = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=18, choices=Status.choices, default=Status.IDENTIFIED)
    treatment = models.CharField(max_length=20, blank=True)
    preventive_measure = models.TextField(blank=True)
    contingency_measure = models.TextField(blank=True)
    occurrence_timing = models.CharField(
        max_length=20,
        choices=OccurrenceTiming.choices,
        default=OccurrenceTiming.UNKNOWN,
    )
    exposure_start_date = models.DateField(null=True, blank=True)
    exposure_end_date = models.DateField(null=True, blank=True)
    expected_occurrence_date = models.DateField(null=True, blank=True)
    trigger_description = models.TextField(blank=True)

    @property
    def level(self):
        return self.probability * self.impact

    @property
    def level_label(self):
        if self.level >= 20:
            return "Crítico"
        if self.level >= 15:
            return "Muito alto"
        if self.level >= 10:
            return "Alto"
        if self.level >= 5:
            return "Moderado"
        return "Baixo"

    @property
    def occurrence_timing_summary(self):
        if self.occurrence_timing == self.OccurrenceTiming.ANY_TIME:
            return "Pode ocorrer a qualquer momento"
        if self.occurrence_timing == self.OccurrenceTiming.EXPOSURE_WINDOW:
            if self.exposure_start_date and self.exposure_end_date:
                return f"De {self.exposure_start_date:%d/%m/%Y} a {self.exposure_end_date:%d/%m/%Y}"
            if self.exposure_start_date:
                return f"A partir de {self.exposure_start_date:%d/%m/%Y}"
            if self.exposure_end_date:
                return f"Até {self.exposure_end_date:%d/%m/%Y}"
            return "Durante um período de exposição ainda não delimitado"
        if self.occurrence_timing == self.OccurrenceTiming.DATE_OR_MILESTONE:
            if self.expected_occurrence_date:
                return f"Data provável: {self.expected_occurrence_date:%d/%m/%Y}"
            return ""
        return "Momento indeterminado"


class RiskEvent(models.Model):
    """Histórico unificado das avaliações e providências de um risco."""

    risk = models.ForeignKey(Risk, on_delete=models.CASCADE, related_name="events")
    event_type = models.CharField(max_length=30)
    assessment_type = models.CharField(max_length=10, blank=True)
    probability = models.PositiveSmallIntegerField(null=True, blank=True)
    impact = models.PositiveSmallIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True)
    decision = models.CharField(max_length=20, blank=True)
    justification = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)
    preventive_measure = models.TextField(blank=True)
    contingency_measure = models.TextField(blank=True)
    occurred_on = models.DateField(null=True, blank=True)
    description = models.TextField(blank=True)
    actual_impact = models.TextField(blank=True)
    actions_taken = models.TextField(blank=True)
    evidence_reference = models.CharField(max_length=255, blank=True)
    completion_summary = models.TextField(blank=True)
    reevaluation_due_date = models.DateField(null=True, blank=True)
    responsible = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="risk_events")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="recorded_risk_events")
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recorded_at", "-id"]
        db_table = "evento_risco"


class RiskAssessment(models.Model):
    class AssessmentType(models.TextChoices):
        CURRENT = "ATUAL", "Avaliação atual"
        INHERENT = "INERENTE", "Risco inerente"
        RESIDUAL = "RESIDUAL", "Risco residual"

    risk = models.ForeignKey(Risk, on_delete=models.CASCADE, related_name="assessments")
    assessment_type = models.CharField(max_length=10, choices=AssessmentType.choices, default=AssessmentType.CURRENT)
    probability = models.PositiveSmallIntegerField()
    impact = models.PositiveSmallIntegerField()
    notes = models.TextField(blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    assessed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-assessed_at", "-id"]

    @property
    def level(self):
        return self.probability * self.impact


class RiskTreatment(models.Model):
    class Decision(models.TextChoices):
        ACCEPT = "ACEITAR", "Aceitar"
        MITIGATE = "MITIGAR", "Mitigar"
        AVOID = "EVITAR", "Evitar"
        TRANSFER = "TRANSFERIR", "Transferir"

    risk = models.ForeignKey(Risk, on_delete=models.CASCADE, related_name="treatments")
    decision = models.CharField(max_length=12, choices=Decision.choices)
    justification = models.TextField(blank=True)
    responsible = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="risk_treatments",
    )
    due_date = models.DateField(null=True, blank=True)
    preventive_measure = models.TextField(blank=True)
    contingency_measure = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_risk_treatments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["risk"], name="one_treatment_per_risk")]
        ordering = ["-created_at", "-id"]


class RiskMaterialization(models.Model):
    class MeasureSource(models.TextChoices):
        PLANNED = "PREVISTA", "Providência prevista adotada"
        NEW = "NOVA", "Nova providência"

    risk = models.ForeignKey(Risk, on_delete=models.CASCADE, related_name="materializations")
    occurred_on = models.DateField()
    description = models.TextField()
    actual_impact = models.TextField()
    actions_taken = models.TextField()
    provision_responsible = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="risk_provisions",
        verbose_name="Responsável pela providência",
    )
    measure_source = models.CharField(max_length=8, choices=MeasureSource.choices, blank=True)
    evidence_reference = models.CharField(max_length=255, blank=True)
    evidence_attachment = models.FileField("Anexo da evidência", upload_to="risk_evidences/%Y/%m/", blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    recorded_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()
        if self._state.adding and self.risk_id and not self.risk.action.can_materialize_risks:
            raise ValidationError("Só é possível materializar um risco com plano de ação em andamento.")
        expected_date = self.risk.expected_occurrence_date if self.risk_id else None
        if expected_date and self.occurred_on and self.occurred_on < expected_date:
            raise ValidationError({
                "occurred_on": "A data da materialização não pode ser anterior à data prevista para a ocorrência do risco."
            })

    class Meta:
        ordering = ["-occurred_on", "-id"]


class RiskNonOccurrence(models.Model):
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="risk_non_occurrences")
    risk = models.ForeignKey(Risk, null=True, blank=True, on_delete=models.CASCADE, related_name="non_occurrences")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recorded_at", "-id"]


class RiskAcceptance(models.Model):
    class Decision(models.TextChoices):
        ACCEPTED = "ACEITO", "Aceito"
        ACCEPTED_WITH_RESERVATIONS = "ACEITO_RESSALVAS", "Aceito com ressalvas"
        NOT_ACCEPTED = "NAO_ACEITO", "Não aceito"

    risk = models.ForeignKey(Risk, on_delete=models.CASCADE, related_name="acceptances")
    authority = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="risk_acceptances",
    )
    decision = models.CharField(max_length=20, choices=Decision.choices)
    justification = models.TextField()
    remedial_actions = models.TextField(blank=True)
    remediation_responsible = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="assigned_risk_remediations",
    )
    reevaluation_due_date = models.DateField(null=True, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recorded_risk_acceptances",
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["risk"], name="one_acceptance_per_risk")]
        ordering = ["-recorded_at", "-id"]


class RiskRemediationSubmission(models.Model):
    acceptance = models.ForeignKey(
        RiskAcceptance,
        on_delete=models.CASCADE,
        related_name="remediation_submissions",
    )
    completion_summary = models.TextField()
    evidence_reference = models.CharField(max_length=255, blank=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="submitted_risk_remediations",
    )
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at", "-id"]


class QuarterlySectorReport(models.Model):
    unit = models.ForeignKey(OrganizationalUnit, on_delete=models.PROTECT)
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT)
    year = models.PositiveSmallIntegerField()
    quarter = models.PositiveSmallIntegerField(choices=[(n, f"{n}º trimestre") for n in range(1, 5)])
    snapshot = models.JSONField(default=dict)
    consolidated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    consolidated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-year", "-quarter", "unit__name"]
        default_permissions = ("view",)
        permissions = [("consolidate_quarterlysectorreport", "Consolidar relatório trimestral do próprio setor")]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quarter__gte=1, quarter__lte=4),
                name="valid_report_quarter",
            )
        ]


class ConsolidatedReport(models.Model):
    """Relatório consolidado para os formatos setorial e trimestral."""

    report_type = models.CharField(max_length=30)
    status = models.CharField(max_length=18, blank=True)
    cycle = models.ForeignKey(ReportCycle, null=True, blank=True, on_delete=models.PROTECT, related_name="consolidated_reports")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="consolidated_reports")
    unit = models.ForeignKey(OrganizationalUnit, on_delete=models.PROTECT, related_name="consolidated_reports")
    prepared_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="prepared_consolidated_reports")
    validator = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="validated_consolidated_reports")
    consolidated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="consolidated_reports_created")
    year = models.PositiveSmallIntegerField(null=True, blank=True)
    quarter = models.PositiveSmallIntegerField(null=True, blank=True)
    period = models.CharField(max_length=120, blank=True)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    snapshot = models.JSONField(default=dict)
    executive_summary = models.TextField(blank=True)
    complements = models.TextField(blank=True)
    next_steps = models.TextField(blank=True)
    management_decision_needed = models.TextField(blank=True)
    validator_comment = models.TextField(blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    validated_at = models.DateTimeField(null=True, blank=True)
    consolidated_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "relatorio"
        indexes = [models.Index(fields=["plan", "unit", "year", "quarter"])]
