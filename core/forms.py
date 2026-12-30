from decimal import Decimal, InvalidOperation

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .activity_weights import sector_weights
from .models import (
    ActionPlan,
    Activity,
    ActivityBlocker,
    ActivityEvidence,
    Indicator,
    IndicatorMeasurement,
    Organization,
    OrganizationalUnit,
    Plan,
    PlanArtifact,
    ReportCycle,
    Risk,
    RiskAcceptance,
    RiskAssessment,
    RiskMaterialization,
    RiskRemediationSubmission,
    RiskTreatment,
    SectorReport,
    StrategicAction,
    StrategicTarget,
    UserProfile,
)


class StrategicTargetForm(forms.ModelForm):
    """Cadastro e edição de meta, vinculada a um objetivo (ou projeto) do plano e, opcionalmente, a uma ação."""

    indicators = forms.ModelMultipleChoiceField(
        queryset=Indicator.objects.none(),
        required=False,
        label="Indicadores que medem esta meta",
        widget=forms.SelectMultiple(attrs={"size": 6}),
        help_text="Opcional. Segure Ctrl para escolher mais de um.",
    )

    class Meta:
        model = StrategicTarget
        fields = ["artifact", "action", "code", "description", "target_value", "unit_of_measure", "reference_period"]
        labels = {
            "artifact": "Item do plano estratégico",
            "action": "Ação estratégica (opcional)",
            "code": "Código",
            "description": "Meta",
            "target_value": "Valor esperado",
            "unit_of_measure": "Unidade de medida",
            "reference_period": "Período de referência",
        }
        help_texts = {
            "code": "Ex.: Mt 01.1",
            "description": "O que deve ser alcançado e até quando.",
            "target_value": "Ex.: 100%, 3 iniciativas, 20 por 100 mil.",
            "reference_period": "Ex.: Anual, Bienal, até 2034.",
        }
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, plan, actions, visible_indicators=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.plan = plan
        self.fields["artifact"].queryset = PlanArtifact.objects.filter(
            plan=plan,
            artifact_type__in=([plan.strategy_artifact_type] if plan.plan_type == Plan.PlanType.PESP else [plan.strategy_artifact_type, PlanArtifact.ArtifactType.PROJECT]),
        ).order_by("code", "title")
        if plan.plan_type == Plan.PlanType.PESP:
            self.fields["artifact"].label = "Ação estratégica"
        self.fields["artifact"].label_from_instance = lambda artifact: f"{artifact.code} · {artifact.title}"
        self.fields["action"].queryset = actions.filter(artifact__plan=plan).order_by("code")
        self.fields["action"].label_from_instance = lambda action: f"{action.code} · {action.title}"
        self.fields["action"].empty_label = "Toda a meta do objetivo (sem ação específica)"
        self.fields["indicators"].queryset = Indicator.objects.filter(artifacts__plan=plan).distinct().order_by("code", "name")
        if visible_indicators is not None:
            self.fields["indicators"].queryset = self.fields["indicators"].queryset.filter(pk__in=visible_indicators.values("pk"))
        self.fields["indicators"].label_from_instance = lambda indicator: f"{indicator.code} · {indicator.name}".strip(" ·")
        if self.instance.pk:
            self.fields["indicators"].initial = self.instance.indicators.all()

    def save(self, commit=True):
        target = super().save(commit=commit)
        if commit:
            target.indicators.set(self.cleaned_data["indicators"])
        return target


class IndicatorDefinitionForm(forms.ModelForm):
    """Edição da ficha (definição) do indicador."""

    class Meta:
        model = Indicator
        fields = ["indicator_type", "formula", "unit_of_measure", "data_source", "baseline", "direction"]
        labels = {
            "indicator_type": "Tipo",
            "formula": "Fórmula",
            "unit_of_measure": "Unidade de medida",
            "data_source": "Fonte de dados",
            "baseline": "Linha de base",
            "direction": "Sentido esperado",
        }
        widgets = {"formula": forms.Textarea(attrs={"rows": 3})}


class IndicatorCreateForm(forms.ModelForm):
    artifacts = forms.ModelMultipleChoiceField(queryset=PlanArtifact.objects.none(), required=True, label="Objetivos e projetos vinculados")
    responsible_units = forms.ModelMultipleChoiceField(queryset=OrganizationalUnit.objects.none(), required=False, label="Setores responsáveis")
    targets = forms.ModelMultipleChoiceField(queryset=StrategicTarget.objects.none(), required=False, label="Metas vinculadas")

    class Meta:
        model = Indicator
        fields = ["code", "name", "indicator_type", "description", "formula", "unit_of_measure", "data_source", "frequency", "direction", "baseline", "responsible_unit"]
        labels = {"code":"Código", "name":"Nome do indicador", "indicator_type":"Tipo", "description":"Objetivo do indicador", "formula":"Fórmula", "unit_of_measure":"Unidade de medida", "data_source":"Fonte de dados", "frequency":"Periodicidade", "direction":"Sentido esperado", "baseline":"Linha de base", "responsible_unit":"Unidade responsável"}
        widgets = {"description":forms.Textarea(attrs={"rows":2}), "formula":forms.Textarea(attrs={"rows":2})}

    def __init__(self, *args, plan, units, targets=None, **kwargs):
        super().__init__(*args, **kwargs)
        artifacts = PlanArtifact.objects.filter(plan=plan, artifact_type__in=([plan.strategy_artifact_type] if plan.plan_type == Plan.PlanType.PESP else [plan.strategy_artifact_type, PlanArtifact.ArtifactType.PROJECT])).order_by("code", "title")
        if plan.plan_type == Plan.PlanType.PESP:
            self.fields["artifacts"].label = "Ações estratégicas vinculadas"
        self.fields["artifacts"].queryset = artifacts
        self.fields["artifacts"].label_from_instance = lambda item: f"{item.code} · {item.title}"
        self.fields["responsible_unit"].queryset = units
        self.fields["responsible_units"].queryset = units
        self.fields["targets"].queryset = targets if targets is not None else StrategicTarget.objects.filter(artifact__plan=plan)
        self.fields["targets"].required = False
        self.fields["responsible_unit"].required = False

    def save(self, commit=True):
        indicator = super().save(commit=commit)
        if commit:
            indicator.artifacts.set(self.cleaned_data["artifacts"])
            indicator.responsible_units.set(self.cleaned_data["responsible_units"])
            indicator.targets.set(self.cleaned_data["targets"])
        return indicator


class IndicatorMeasurementForm(forms.ModelForm):
    measurement_date = forms.DateField(label="Data da aferição", widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))
    activities = forms.ModelMultipleChoiceField(
        queryset=Activity.objects.none(), required=False, label="Atividades que contribuíram",
        widget=forms.SelectMultiple(attrs={"size": 5, "data-activity-selector": "true"}),
        help_text="Opcional. Clique nas atividades para adicioná-las à seleção; as escolhidas ficam listadas abaixo.",
    )

    class Meta:
        model = IndicatorMeasurement
        fields = [
            "description",
            "activities",
            "measured_by",
            "measured_value",
            "source_reference",
            "evidence_attachment",
            "note",
        ]
        labels = {
            "description": "Descrição da aferição",
            "measured_by": "Responsável pela aferição",
            "measured_value": "Resultado aferido",
            "source_reference": "Referência da fonte",
            "evidence_attachment": "Anexar evidência da aferição",
            "note": "Observações",
        }
        widgets = {
            "note": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, activities=None, **kwargs):
        self.indicator = kwargs.pop("indicator", None)
        super().__init__(*args, **kwargs)
        self.indicator = self.indicator or getattr(self.instance, "indicator", None)
        if activities is not None:
            self.fields["activities"].queryset = activities.order_by("action_plan__action__code", "position", "title")
        self.fields["activities"].label_from_instance = lambda activity: (
            f"{activity.action_plan.action.code} · {activity.title}"
        )
        for name in ["measured_by"]:
            self.fields[name].required = True
        self.initial.setdefault("measurement_date", self.instance.measurement_date)
        self.order_fields(["description", "activities", "measured_by", "measurement_date", "measured_value", "source_reference", "evidence_attachment", "note"])
        measured_by = self.fields["measured_by"]
        measured_by.queryset = get_user_model().objects.filter(is_active=True).order_by("first_name", "last_name", "username")
        measured_by.label_from_instance = lambda user: user.get_full_name() or user.username
        measured_by.empty_label = "Selecione quem realizou a aferição"
        measured_by.help_text = "O setor da pessoa selecionada será registrado como setor responsável pela aferição."
        self.fields["description"].help_text = "Nome curto para identificar esta aferição na lista."
        self.fields["measured_value"].help_text = "Informe o valor apurado. Use apenas o número para calcular o semáforo."
        self.fields["source_reference"].help_text = "Informe planilha, processo SEI, sistema ou documento que comprove o resultado."
        self.fields["evidence_attachment"].help_text = "Anexe a planilha, relatório, PDF, imagem ou outro arquivo comprobatório, quando houver."

    def clean(self):
        cleaned = super().clean()
        value = cleaned.get("measured_value")
        unit = (self.indicator.measurement_unit if self.indicator else "").strip()
        if value and unit.startswith("%"):
            normalized = str(value).strip().replace("%", "").replace(" ", "")
            if "," in normalized and "." in normalized:
                normalized = normalized.replace(".", "").replace(",", ".")
            else:
                normalized = normalized.replace(",", ".")
            try:
                percentage = Decimal(normalized)
            except InvalidOperation:
                percentage = None
            if percentage is None or not Decimal("1") <= percentage <= Decimal("100"):
                self.add_error("measured_value", "Para indicadores em %, informe um valor entre 1 e 100.")
        elif value:
            normalized = str(value).strip().replace(" ", "")
            try:
                absolute = Decimal(normalized)
            except InvalidOperation:
                absolute = None
            if absolute is None or absolute < Decimal("1") or absolute != absolute.to_integral_value():
                self.add_error("measured_value", "Para este indicador, informe um número inteiro a partir de 1.")
        when = cleaned.get("measurement_date")
        if when:
            self.instance.period_start = when
            self.instance.period_end = when
            self.instance.reference_period = f"{when:%d/%m/%Y}"
        return cleaned

class ReportCycleForm(forms.ModelForm):
    class Meta:
        model = ReportCycle
        fields = ["name", "plan", "period_start", "period_end", "due_date", "participating_units"]
        labels = {
            "name": "Nome do ciclo",
            "plan": "Plano",
            "period_start": "Início do período",
            "period_end": "Fim do período",
            "due_date": "Prazo para envio",
            "participating_units": "Unidades participantes",
        }
        widgets = {
            "period_start": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "period_end": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "due_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "participating_units": forms.SelectMultiple(attrs={"size": 7}),
        }

    def __init__(self, *args, plans=None, units=None, **kwargs):
        super().__init__(*args, **kwargs)
        if plans is not None:
            self.fields["plan"].queryset = plans
        if units is not None:
            self.fields["participating_units"].queryset = units

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("period_start")
        end = cleaned_data.get("period_end")
        due = cleaned_data.get("due_date")
        if start and end and start > end:
            self.add_error("period_end", "O fim do período não pode ser anterior ao início.")
        if end and due and due < end:
            self.add_error("due_date", "O prazo para envio não pode ser anterior ao fim do período.")
        return cleaned_data


class SectorReportForm(forms.ModelForm):
    class Meta:
        model = SectorReport
        fields = ["executive_summary", "complements", "next_steps", "management_decision_needed", "validator"]
        labels = {
            "executive_summary": "Síntese dos resultados alcançados",
            "complements": "Complementos, dificuldades e providências",
            "next_steps": "Próximos passos",
            "management_decision_needed": "Necessidade de decisão da gestão",
            "validator": "Pessoa responsável pela validação",
        }
        widgets = {
            "executive_summary": forms.Textarea(attrs={"rows": 4}),
            "complements": forms.Textarea(attrs={"rows": 4}),
            "next_steps": forms.Textarea(attrs={"rows": 3}),
            "management_decision_needed": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, current_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        validators = get_user_model().objects.filter(is_active=True).order_by("username")
        if current_user:
            validators = validators.exclude(pk=current_user.pk)
        self.fields["validator"].queryset = validators
        self.fields["validator"].help_text = "Deve ser uma pessoa diferente de quem prepara e envia o relatório."


class ReportValidationForm(forms.Form):
    decision = forms.ChoiceField(
        label="Decisão",
        choices=(("APPROVE", "Aprovar relatório"), ("RETURN", "Devolver para correção")),
    )
    comment = forms.CharField(label="Manifestação do validador", widget=forms.Textarea(attrs={"rows": 4}))
    resubmission_due_date = forms.DateField(
        label="Novo prazo para reapresentação",
        required=False,
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("decision") == "RETURN" and not cleaned_data.get("resubmission_due_date"):
            self.add_error("resubmission_due_date", "Informe o novo prazo para a correção.")
        return cleaned_data


class ActionPlanExecutionForm(forms.ModelForm):
    class Meta:
        model = StrategicAction
        fields = ["title", "description", "due_date", "status", "participating_units", "funding_sources"]
        labels = {
            "title": "Título da ação estratégica",
            "description": "Descrição",
            "due_date": "Prazo da ação",
            "status": "Situação da ação",
            "participating_units": "Unidades participantes",
            "funding_sources": "Fontes de financiamento",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "due_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "participating_units": forms.SelectMultiple(attrs={"size": 6}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["participating_units"].queryset = OrganizationalUnit.objects.order_by("name")


class ActionPlanManagerForm(forms.ModelForm):
    class Meta:
        model = ActionPlan
        fields = ["manager"]
        labels = {"manager": "Responsável pelo plano"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["manager"].queryset = get_user_model().objects.filter(is_active=True).order_by("username")


class ActivityForm(forms.ModelForm):
    """Cadastro de atividade operacional dentro de um plano de ação."""

    requires_financial_resource = forms.TypedChoiceField(
        choices=(("NAO", "Não"), ("SIM", "Sim")),
        coerce=lambda value: value == "SIM",
        empty_value=False,
        label="Esta atividade demandará recurso financeiro?",
        widget=forms.RadioSelect(attrs={"data-financial-toggle": "true"}),
    )

    measurement_date = forms.DateField(
        required=False, label="Data da aferição",
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        help_text="Informe a data para consultar a meta do período.",
    )
    measured_value = forms.CharField(
        required=False, max_length=120, label="Valor da aferição do indicador",
        help_text="Opcional. Se preenchido, registra uma nova aferição do indicador ligada a esta atividade.",
    )

    class Meta:
        model = Activity
        fields = [
            "title",
            "description",
            "indicator",
            "related_indicators",
            "measurement_date",
            "measured_value",
            "executor",
            "execution_unit",
            "weight",
            "start_date",
            "end_date",
            "progress",
            "status",
            "expected_delivery",
            "requires_financial_resource",
            "planned_cost",
            "disbursed_cost",
            "funding_source",
            "funding_source_other",
            "financial_responsible_unit",
            "financial_reference",
        ]
        labels = {
            "title": "Atividade ou tarefa",
            "description": "Descrição",
            "executor": "Responsável pela execução",
            "weight": "Peso na Ação Estratégica",
            "start_date": "Data de início",
            "end_date": "Data de conclusão",
            "progress": "Percentual executado (%)",
            "status": "Situação",
            "expected_delivery": "Entrega ou produto previsto",
            "planned_cost": "Recurso financeiro previsto (R$)",
            "disbursed_cost": "Valor desembolsado (R$)",
            "funding_source": "Fonte de financiamento",
            "funding_source_other": "Outra fonte — especificar",
            "financial_responsible_unit": "Unidade que acompanha a execução financeira",
            "financial_reference": "Referência financeira (processo, convênio ou observação)",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "related_indicators": forms.CheckboxSelectMultiple,
            "start_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "end_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "weight": forms.NumberInput(attrs={"min": "1", "max": "100", "step": "1"}),
            "progress": forms.NumberInput(attrs={"min": "0", "max": "100", "step": "0.01"}),
            "planned_cost": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
            "disbursed_cost": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
        }

    def __init__(self, *args, action_plan, indicators, measurable_ids=(), other_plans=(), **kwargs):
        """Recebe os indicadores disponíveis; `indicators` é None sem permissão de consulta.

        `other_plans` lista pares (plano, indicadores que a pessoa pode aferir nele).
        """
        super().__init__(*args, **kwargs)
        self.action_plan = action_plan
        self.measurable_ids = set(measurable_ids)
        self.measurement_forms = []
        action = action_plan.action
        if indicators is None:
            self.fields.pop("indicator")
        else:
            field = self.fields["indicator"]
            field.queryset = Indicator.objects.filter(
                Q(pk__in=indicators.values("pk")) | Q(pk=self.instance.indicator_id)
            ).order_by("code", "name")
            has_options = field.queryset.exists()
            # Atividades antigas, ainda sem indicador, continuam editáveis.
            field.required = has_options and (not self.instance.pk or bool(self.instance.indicator_id))
            field.empty_label = "Selecione o indicador" if has_options else "Nenhum indicador vinculado a esta ação"
        if indicators is None or not self.measurable_ids:
            self.fields.pop("measurement_date")
            self.fields.pop("measured_value")
            other_plans = ()
        if other_plans:
            related = self.fields["related_indicators"]
            related.queryset = Indicator.objects.filter(pk__in=[item.pk for _, items in other_plans for item in items])
            related.choices = [(str(plan), [(item.pk, str(item)) for item in items]) for plan, items in other_plans]
        else:
            self.fields.pop("related_indicators")
        unit_ids = set(action.participating_units.values_list("pk", flat=True))
        unit_ids.add(action.coordinating_unit_id)
        self.fields["execution_unit"].queryset = OrganizationalUnit.objects.filter(pk__in=unit_ids).order_by("name")
        self.fields["execution_unit"].empty_label = None
        self.initial["execution_unit"] = (
            self.instance.execution_unit_id if self.instance.execution_unit_id in unit_ids else action.coordinating_unit_id
        )
        self.fields["executor"].queryset = get_user_model().objects.filter(is_active=True).order_by("username")
        self.fields["financial_responsible_unit"].queryset = OrganizationalUnit.objects.order_by("name")
        self.fields["progress"].help_text = "Com 0%, a atividade permanece não iniciada. Um percentual acima de 0% inicia a execução; a evidência com anexo conclui a atividade em 100%."
        self.fields["start_date"].required = True
        self.fields["end_date"].required = True
        self.fields["weight"].help_text = "Informe um peso inteiro, dentro da cota do setor responsável. Os 100% da ação são divididos igualmente entre os setores vinculados."
        has_financial_resource = self.instance.pk and any(
            [
                self.instance.planned_cost,
                self.instance.disbursed_cost,
                self.instance.funding_source,
                self.instance.financial_responsible_unit_id,
                self.instance.financial_reference,
            ]
        )
        self.initial["requires_financial_resource"] = "SIM" if has_financial_resource else "NAO"
        if not self.instance.pk:
            self.fields.pop("progress", None)
            self.fields.pop("status", None)

    def _clean_measurement(self, cleaned_data):
        value = (cleaned_data.get("measured_value") or "").strip()
        indicator = cleaned_data.get("indicator")
        when = cleaned_data.get("measurement_date")
        if not value:
            return
        if "indicator" in self.errors or "measurement_date" in self.errors:
            return
        if not indicator:
            self.add_error("indicator", "Selecione o indicador que foi aferido.")
            return
        if not when:
            self.add_error("measurement_date", "Informe a data da aferição.")
            return
        if indicator.pk not in self.measurable_ids:
            self.add_error("measured_value", "Você não pode registrar aferições deste indicador, que pertence a outro setor.")
            return
        # Reaproveita as regras do cadastro de aferições; quem registra é definido na view.
        forms_by_indicator = []
        for item in [indicator, *(cleaned_data.get("related_indicators") or [])]:
            form = IndicatorMeasurementForm({"measured_value": value, "measurement_date": when.isoformat(),
                                             "description": cleaned_data.get("title", "")}, indicator=item)
            form.fields["measured_by"].required = False
            if form.is_valid():
                forms_by_indicator.append((item, form))
                continue
            for error in form.errors.get("measured_value", []):
                self.add_error("measured_value", error if item == indicator else f"{item.code or item.name}: {error}")
        if not self.errors:
            self.measurement_forms = forms_by_indicator

    def _save_m2m(self):
        # Vínculos com planos que a pessoa não acessa não aparecem no formulário e devem ser mantidos.
        hidden = []
        if "related_indicators" in self.fields:
            hidden = list(self.instance.related_indicators.exclude(pk__in=self.fields["related_indicators"].queryset))
        super()._save_m2m()
        self.instance.related_indicators.add(*hidden)

    def clean_execution_unit(self):
        return self.cleaned_data["execution_unit"] or self.action_plan.action.coordinating_unit

    def clean_weight(self):
        weight = self.cleaned_data["weight"]
        unit = self.cleaned_data.get("execution_unit")
        if unit is None:  # o erro já aparece no campo do setor
            return weight
        sector = sector_weights(
            self.action_plan.action, self.action_plan.activities.exclude(pk=self.instance.pk)
        )[unit.pk]
        quota, remaining = sector["quota"], max(0, sector["remaining"])
        if weight > quota:
            raise forms.ValidationError(f"A cota deste setor é de {quota}% da ação. Informe um peso de até {quota}%.")
        if self.instance.pk:
            changed = {"weight", "execution_unit"} & set(self.changed_data)
            if changed and weight > remaining:
                raise forms.ValidationError(f"O peso excede a cota de {quota}% do setor. Restam {remaining}% para distribuir.")
        elif weight + len(sector["activities"]) > quota:
            raise forms.ValidationError("Reserve ao menos 1% para cada atividade já cadastrada neste setor.")
        return weight

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get("start_date")
        end_date = cleaned_data.get("end_date")
        if start_date and end_date and start_date > end_date:
            self.add_error("end_date", "A data de conclusão não pode ser anterior à data de início.")

        self._clean_measurement(cleaned_data)

        progress = cleaned_data.get("progress")
        status = cleaned_data.get("status")
        if status == StrategicAction.Status.COMPLETED or progress == 100:
            has_evidence = self.instance.pk and self.instance.evidences.exclude(attachment="").exists()
            if not has_evidence:
                self.add_error(
                    "status",
                    "Para concluir a atividade, registre ao menos uma evidência com anexo (ícone de documento na lista de atividades).",
                )
            else:
                cleaned_data["progress"] = Decimal("100")
                cleaned_data["status"] = StrategicAction.Status.COMPLETED
        elif progress is not None and status in (StrategicAction.Status.NOT_STARTED, StrategicAction.Status.IN_PROGRESS):
            cleaned_data["status"] = StrategicAction.Status.IN_PROGRESS if progress > 0 else StrategicAction.Status.NOT_STARTED

        requires_financial_resource = cleaned_data.get("requires_financial_resource")
        planned_cost = cleaned_data.get("planned_cost")
        disbursed_cost = cleaned_data.get("disbursed_cost")
        funding_source = cleaned_data.get("funding_source")
        funding_source_other = cleaned_data.get("funding_source_other")
        if requires_financial_resource and (planned_cost or disbursed_cost) and not funding_source:
            self.add_error("funding_source", "Informe a fonte de financiamento quando houver recurso financeiro ou desembolso.")
        if requires_financial_resource and funding_source == Activity.FundingSource.OTHER and not funding_source_other:
            self.add_error("funding_source_other", "Especifique a outra fonte de financiamento.")
        if not requires_financial_resource:
            cleaned_data["planned_cost"] = None
            cleaned_data["disbursed_cost"] = None
            cleaned_data["funding_source"] = ""
            cleaned_data["funding_source_other"] = ""
            cleaned_data["financial_responsible_unit"] = None
            cleaned_data["financial_reference"] = ""
        return cleaned_data


class ActivityCompletionForm(forms.Form):
    end_date = forms.DateField(
        label="Data de conclusão",
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )

    def __init__(self, *args, activity, **kwargs):
        super().__init__(*args, **kwargs)
        self.activity = activity
        self.initial["end_date"] = activity.end_date

    def clean_end_date(self):
        end_date = self.cleaned_data["end_date"]
        if self.activity.start_date and end_date < self.activity.start_date:
            raise forms.ValidationError("A data de conclusão não pode ser anterior à data de início.")
        return end_date


class ActivityProgressForm(forms.ModelForm):
    class Meta:
        model = Activity
        fields = ["progress"]
        labels = {"progress": "Percentual executado (%)"}
        widgets = {"progress": forms.TextInput(attrs={"inputmode": "numeric", "pattern": "[0-9]{1,3}", "maxlength": "3", "autocomplete": "off"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound and self.instance.pk:
            self.initial["progress"] = int(self.instance.progress)

    def clean_progress(self):
        progress = self.cleaned_data["progress"]
        raw = str(self.data.get(self.add_prefix("progress"), "")) if self.is_bound else str(progress)
        if not raw.isascii() or not raw.isdecimal() or len(raw) > 3:
            raise forms.ValidationError("Informe apenas números inteiros, com até três dígitos.")
        if not 0 <= progress <= 100:
            raise forms.ValidationError("Informe um percentual entre 0 e 100%.")
        if progress != progress.to_integral_value():
            raise forms.ValidationError("Informe um percentual inteiro, com até três dígitos.")
        if progress == 100 and not self.instance.end_date:
            raise forms.ValidationError("Informe a data de conclusão antes de concluir a atividade.")
        last_pending = not self.instance.action_plan.activities.exclude(pk=self.instance.pk).exclude(
            status=StrategicAction.Status.COMPLETED,
        ).filter(progress__lt=100).exists()
        has_plan_evidence = self.instance.action_plan.activities.filter(evidences__attachment__gt="").exists()
        requires_completion_checks = last_pending and not has_plan_evidence
        if progress == 100 and requires_completion_checks and not self.instance.evidences.exclude(attachment="").exists():
            raise forms.ValidationError("Para concluir a atividade, registre ao menos uma evidência com anexo.")
        if progress == 100 and requires_completion_checks and not (self.instance.blocker_checked or self.instance.blockers.exists()):
            raise forms.ValidationError("Para concluir a atividade, informe se houve impedimento.")
        if progress == 100 and requires_completion_checks and not self.instance.risk_checked:
            raise forms.ValidationError("Para concluir a atividade, informe se houve ou não ocorrência de risco.")
        return progress


class EvidenceTypeSelect(forms.Select):
    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        if value == "":
            option["attrs"]["disabled"] = True
        return option


class ActivityEvidenceForm(forms.ModelForm):
    class Meta:
        model = ActivityEvidence
        fields = ["title", "evidence_type", "description", "reference", "url", "attachment"]
        labels = {
            "title": "Título da evidência",
            "evidence_type": "Tipo",
            "description": "Descrição",
            "reference": "Número do processo SEI",
            "url": "URL",
            "attachment": "Anexo",
        }
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["evidence_type"].widget = EvidenceTypeSelect()
        self.fields["evidence_type"].choices = [("", "Selecione o tipo"), *ActivityEvidence.EvidenceType.choices]
        self.fields["attachment"].required = not bool(self.instance.pk)
        if self.instance.pk:
            self.fields["attachment"].widget = forms.FileInput()
        self.fields["attachment"].help_text = "Obrigatório. Ao salvar a evidência, a atividade será concluída automaticamente com 100% de execução."

    def clean(self):
        cleaned_data = super().clean()
        evidence_type = cleaned_data.get("evidence_type")
        url = cleaned_data.get("url")
        attachment = cleaned_data.get("attachment")
        url_types = {ActivityEvidence.EvidenceType.LINK, ActivityEvidence.EvidenceType.SEI}
        if evidence_type == ActivityEvidence.EvidenceType.LINK:
            if not url:
                self.add_error("url", "Informe a URL da evidência.")
            cleaned_data["attachment"] = False
        elif evidence_type == ActivityEvidence.EvidenceType.SEI:
            if not url and not cleaned_data.get("reference") and not attachment:
                self.add_error("reference", "Informe a referência SEI, URL ou anexe o documento.")
        elif evidence_type:
            if not attachment and not (self.instance.pk and self.instance.attachment):
                self.add_error("attachment", "Anexe a evidência para este tipo.")
            cleaned_data["url"] = ""
            if evidence_type != ActivityEvidence.EvidenceType.SEI:
                cleaned_data["reference"] = ""
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        if instance.evidence_type == ActivityEvidence.EvidenceType.LINK:
            instance.attachment = ""
        elif instance.evidence_type != ActivityEvidence.EvidenceType.SEI:
            instance.url = ""
        if commit:
            instance.save()
            self.save_m2m()
        return instance


class ActivityBlockerForm(forms.ModelForm):
    resolution_owner_choice = forms.ChoiceField(label="Responsável pela solução")
    has_expected_resolution = forms.TypedChoiceField(
        label="Possui previsão de desbloqueio?",
        choices=(("nao", "Não"), ("sim", "Sim")),
        coerce=lambda value: value == "sim",
        empty_value=False,
    )

    class Meta:
        model = ActivityBlocker
        fields = ["description", "blocked_on", "expected_resolution_date", "status", "resolution_note", "evidence_attachment"]
        labels = {
            "description": "Impedimento identificado",
            "evidence_attachment": "Anexo da evidência",
            "blocked_on": "Data do bloqueio",
            "expected_resolution_date": "Previsão de desbloqueio",
            "status": "Situação",
            "resolution_note": "Providência ou solução adotada",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "evidence_attachment": forms.FileInput(),
            "resolution_note": forms.Textarea(attrs={"rows": 2}),
            "blocked_on": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "expected_resolution_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        data = args[0] if args else kwargs.get("data")
        prefix = kwargs.get("prefix")
        key = f"{prefix}-" if prefix else ""
        if data is not None and key + "resolution_owner_choice" not in data and data.get(key + "resolution_owner"):
            data = data.copy()
            data[key + "resolution_owner_choice"] = "user:" + str(data[key + "resolution_owner"])
            if args:
                args = (data, *args[1:])
            else:
                kwargs["data"] = data
        super().__init__(*args, **kwargs)
        self.initial["has_expected_resolution"] = bool(self.instance.expected_resolution_date)
        self.fields["has_expected_resolution"].required = False
        self.fields["expected_resolution_date"].required = False
        self.fields["resolution_note"].required = False
        self.fields["resolution_note"].help_text = "Informe a providência ou solução adotada."
        users = get_user_model().objects.filter(is_active=True).order_by("first_name", "last_name", "username")
        self.fields["resolution_owner_choice"].choices = [
            ("", "Selecione o responsável"),
            *[(f"user:{user.pk}", user.get_full_name() or user.username) for user in users],
            *[(f"external:{value}", label) for value, label in ActivityBlocker.ExternalOwnerType.choices],
        ]
        if self.instance.pk:
            if self.instance.external_owner_type:
                self.initial["resolution_owner_choice"] = f"external:{self.instance.external_owner_type}"
            elif self.instance.resolution_owner_id:
                self.initial["resolution_owner_choice"] = f"user:{self.instance.resolution_owner_id}"
        self.order_fields(["description", "blocked_on", "has_expected_resolution", "expected_resolution_date", "resolution_owner_choice", "status", "resolution_note", "evidence_attachment"])

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("status") == ActivityBlocker.Status.RESOLVED and not cleaned.get("resolution_note"):
            self.add_error("resolution_note", "Informe a providência ou solução adotada.")
        if cleaned.get("has_expected_resolution") and not cleaned.get("expected_resolution_date"):
            self.add_error("expected_resolution_date", "Informe a previsão de desbloqueio.")
        if not cleaned.get("has_expected_resolution"):
            cleaned["expected_resolution_date"] = None
        return cleaned

    def save(self, commit=True):
        blocker = super().save(commit=False)
        if not blocker.blocked_on:
            blocker.blocked_on = timezone.localdate()
        choice = self.cleaned_data["resolution_owner_choice"]
        if choice.startswith("user:"):
            blocker.resolution_owner_id = int(choice.split(":", 1)[1])
            blocker.external_owner_type = ""
        else:
            blocker.resolution_owner = None
            blocker.external_owner_type = choice.split(":", 1)[1]
        if commit:
            blocker.save()
        return blocker


def validate_risk_timing(form, cleaned_data):
    timing = cleaned_data.get("occurrence_timing")
    exposure_start = cleaned_data.get("exposure_start_date")
    exposure_end = cleaned_data.get("exposure_end_date")
    if timing == Risk.OccurrenceTiming.EXPOSURE_WINDOW:
        if not exposure_start and not exposure_end:
            form.add_error("exposure_start_date", "Informe ao menos o início ou o fim do período provável.")
        elif exposure_start and exposure_end and exposure_start > exposure_end:
            form.add_error("exposure_end_date", "O fim do período não pode ser anterior ao início.")
    else:
        cleaned_data["exposure_start_date"] = None
        cleaned_data["exposure_end_date"] = None
    return cleaned_data


def validate_treatment_measures(form, cleaned_data, decision):
    if decision and decision not in (RiskTreatment.Decision.ACCEPT, "Aceitar"):
        for name in ("preventive_measure", "contingency_measure"):
            if name in form.fields and not cleaned_data.get(name, "").strip():
                form.add_error(name, "Informe esta medida para a resposta escolhida.")
    return cleaned_data


class TargetRiskForm(forms.ModelForm):
    target = forms.ModelChoiceField(queryset=StrategicTarget.objects.none(), label="Meta afetada")

    def __init__(self, *args, target_action=None, **kwargs):
        super().__init__(*args, **kwargs)
        if target_action:
            self.set_target_plans([target_action.artifact.plan_id])

    def set_target_plans(self, plan_ids):
        field = self.fields["target"]
        field.queryset = StrategicTarget.objects.filter(artifact__plan_id__in=plan_ids).order_by("code")
        field.label_from_instance = lambda target: f"{target.code} · {target.description}"


class ActivityRiskForm(TargetRiskForm):
    treatment_responsible = forms.ModelChoiceField(queryset=get_user_model().objects.filter(is_active=True), label="Responsável pelo tratamento")
    treatment = forms.ChoiceField(
        choices=(("", "---------"), ("Evitar", "Evitar"), ("Mitigar", "Mitigar"), ("Transferir", "Transferir"), ("Aceitar", "Aceitar")),
        required=True,
        label="Resposta ao risco",
    )

    class Meta:
        model = Risk
        fields = [
            "target",
            "title",
            "cause",
            "treatment_responsible",
            "probability",
            "impact",
            "status",
            "occurrence_timing",
            "exposure_start_date",
            "exposure_end_date",
            "trigger_description",
            "treatment",
            "preventive_measure",
            "contingency_measure",
        ]
        labels = {
            "title": "Risco identificado",
            "cause": "Causa",
            "treatment_responsible": "Responsável pelo tratamento",
            "probability": "Probabilidade (1 a 5)",
            "impact": "Impacto (1 a 5)",
            "status": "Situação",
            "occurrence_timing": "Quando o risco pode ocorrer?",
            "exposure_start_date": "Início do período",
            "exposure_end_date": "Fim do período",
            "trigger_description": "Marco, sinal ou condição de ocorrência (opcional)",
            "preventive_measure": "Medida preventiva",
            "contingency_measure": "Medida de contingência",
        }
        widgets = {
            "exposure_start_date": forms.DateInput(attrs={"type": "date"}),
            "exposure_end_date": forms.DateInput(attrs={"type": "date"}),
            "cause": forms.Textarea(attrs={"rows": 2}),
            "preventive_measure": forms.Textarea(attrs={"rows": 2}),
            "contingency_measure": forms.Textarea(attrs={"rows": 2}),
            "probability": forms.NumberInput(attrs={"min": 1, "max": 5}),
            "impact": forms.NumberInput(attrs={"min": 1, "max": 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["occurrence_timing"].choices = [("", "Selecione quando pode ocorrer"), *Risk.OccurrenceTiming.choices]
        self.initial.setdefault("occurrence_timing", "")
        self.fields["treatment_responsible"].queryset = get_user_model().objects.filter(is_active=True).order_by("username")

    def clean_probability(self):
        value = self.cleaned_data["probability"]
        if not 1 <= value <= 5:
            raise forms.ValidationError("Informe um valor entre 1 e 5.")
        return value

    def clean_impact(self):
        value = self.cleaned_data["impact"]
        if not 1 <= value <= 5:
            raise forms.ValidationError("Informe um valor entre 1 e 5.")
        return value

    def clean(self):
        data = validate_risk_timing(self, super().clean())
        return validate_treatment_measures(self, data, data.get("treatment"))


class InitialActivityRiskForm(ActivityRiskForm):
    """Risco previsto cadastrado junto com a nova atividade."""

    class Meta(ActivityRiskForm.Meta):
        fields = [field for field in ActivityRiskForm.Meta.fields if field != "status"]


class RiskIdentificationForm(TargetRiskForm):
    treatment_responsible = forms.ModelChoiceField(queryset=get_user_model().objects.filter(is_active=True), label="Responsável pelo tratamento")
    treatment_decision = forms.ChoiceField(
        choices=(("", "Selecione a resposta"), *RiskTreatment.Decision.choices),
        required=True,
        label="Resposta inicial ao risco",
    )

    class Meta:
        model = Risk
        fields = [
            "target",
            "title",
            "cause",
            "treatment_responsible",
            "probability",
            "impact",
            "occurrence_timing",
            "exposure_start_date",
            "exposure_end_date",
            "trigger_description",
            "treatment_decision",
            "preventive_measure",
            "contingency_measure",
        ]
        labels = {
            "title": "Risco identificado",
            "cause": "Causa",
            "treatment_responsible": "Responsável pelo tratamento",
            "probability": "Probabilidade (1 a 5)",
            "impact": "Impacto (1 a 5)",
            "occurrence_timing": "Quando o risco pode ocorrer?",
            "exposure_start_date": "Início do período",
            "exposure_end_date": "Fim do período",
            "trigger_description": "Marco, sinal ou condição de ocorrência (opcional)",
            "preventive_measure": "Medida preventiva",
            "contingency_measure": "Medida de contingência",
        }
        widgets = {
            "cause": forms.Textarea(attrs={"rows": 2}),
            "preventive_measure": forms.Textarea(attrs={"rows": 2}),
            "contingency_measure": forms.Textarea(attrs={"rows": 2}),
            "probability": forms.NumberInput(attrs={"min": 1, "max": 5}),
            "impact": forms.NumberInput(attrs={"min": 1, "max": 5}),
            "occurrence_timing": forms.Select(attrs={"data-occurrence-timing": "true"}),
            "exposure_start_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "exposure_end_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "trigger_description": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, action_plan, **kwargs):
        super().__init__(*args, target_action=action_plan.action, **kwargs)
        catalog = risk_target_catalog(StrategicAction.objects.filter(pk=action_plan.action_id))
        self.fields["target"].queryset = StrategicTarget.objects.filter(pk__in=catalog["targets"])
        self.fields["occurrence_timing"].choices = [("", "Selecione quando pode ocorrer"), *Risk.OccurrenceTiming.choices]
        self.initial.setdefault("occurrence_timing", "")
        self.fields["treatment_responsible"].queryset = get_user_model().objects.filter(is_active=True).order_by("username")

    def clean_probability(self):
        value = self.cleaned_data["probability"]
        if not 1 <= value <= 5:
            raise forms.ValidationError("Informe um valor entre 1 e 5.")
        return value

    def clean_impact(self):
        value = self.cleaned_data["impact"]
        if not 1 <= value <= 5:
            raise forms.ValidationError("Informe um valor entre 1 e 5.")
        return value

    def clean(self):
        data = validate_risk_timing(self, super().clean())
        return validate_treatment_measures(self, data, data.get("treatment_decision"))


class ActivityPlanningRiskForm(RiskIdentificationForm):
    """Risco da atividade que está sendo cadastrada no mesmo envio."""

    class Meta(RiskIdentificationForm.Meta):
        fields = [field for field in RiskIdentificationForm.Meta.fields if field != "activity"]

    def __init__(self, *args, **kwargs):
        TargetRiskForm.__init__(self, *args, **kwargs)
        self.fields["occurrence_timing"].choices = [("", "Selecione quando pode ocorrer"), *Risk.OccurrenceTiming.choices]
        self.initial.setdefault("occurrence_timing", "")
        self.fields["treatment_responsible"].queryset = get_user_model().objects.filter(is_active=True).order_by("username")

    def clean(self):
        # O cadastro inicial pode registrar a resposta antes de detalhar as
        # medidas; elas continuam editáveis no acompanhamento do risco.
        return validate_risk_timing(self, forms.ModelForm.clean(self))


ActivityPlanningRiskFormSet = forms.formset_factory(
    ActivityPlanningRiskForm, extra=0, can_delete=True,
    max_num=20, validate_max=True,
)


def risk_target_catalog(actions):
    """Relaciona as metas às ações autorizadas e aos objetivos da hierarquia do plano."""
    artifacts = PlanArtifact.objects.filter(plan_id__in=actions.values("artifact__plan_id")).in_bulk()
    def ancestry(pk):
        ids = []
        while pk in artifacts and pk not in ids:
            ids.append(pk)
            pk = artifacts[pk].parent_id
        return ids

    branches = {}
    action_objectives = {}
    for action in actions.prefetch_related("related_objectives"):
        branch = set(ancestry(action.artifact_id))
        for objective in action.related_objectives.all():
            branch.update(ancestry(objective.pk))
        branches[action.pk] = branch
        action_objectives[action.pk] = sorted(pk for pk in branch if artifacts[pk].artifact_type in ("OBJETIVO", "ACAO"))

    targets = {}
    for target in StrategicTarget.objects.filter(artifact_id__in=artifacts):
        compatible = [pk for pk, branch in branches.items()
                      if (pk == target.action_id if target.action_id else target.artifact_id in branch)]
        if compatible:
            objectives = [pk for pk in ancestry(target.artifact_id) if artifacts[pk].artifact_type in ("OBJETIVO", "ACAO")]
            if not objectives:
                objectives = sorted({obj for pk in compatible for obj in action_objectives[pk]})
            targets[target.pk] = {"actions": compatible, "objectives": objectives}
    return {"actions": action_objectives, "targets": targets}


class RiskCreateForm(RiskIdentificationForm):
    objective = forms.ModelChoiceField(queryset=PlanArtifact.objects.none(), required=False,
                                       label="Objetivo (opcional)", empty_label="Todos os objetivos")
    action = forms.ModelChoiceField(queryset=StrategicAction.objects.none(), required=False,
                                    label="Ação estratégica (opcional)", empty_label="Todas as ações")
    field_order = ["objective", "action", "target", "title", "cause", "treatment_responsible", "probability", "impact"]

    def __init__(self, *args, actions, **kwargs):
        TargetRiskForm.__init__(self, *args, **kwargs)
        self.catalog = risk_target_catalog(actions)
        self.fields["action"].queryset = actions
        objective_ids = {pk for ids in self.catalog["actions"].values() for pk in ids}
        self.fields["objective"].queryset = PlanArtifact.objects.filter(pk__in=objective_ids).order_by("code")
        self.fields["target"].queryset = StrategicTarget.objects.filter(pk__in=self.catalog["targets"]).order_by("code")
        self.fields["target"].label_from_instance = lambda target: f"{target.code} · {target.description}"
        self.fields["occurrence_timing"].choices = [("", "Selecione quando pode ocorrer"), *Risk.OccurrenceTiming.choices]
        self.initial.setdefault("occurrence_timing", "")
        self.fields["treatment_responsible"].queryset = get_user_model().objects.filter(is_active=True).order_by("username")

    def clean(self):
        data = super().clean()
        target, action, objective = (data.get(key) for key in ("target", "action", "objective"))
        if not target:
            return data
        entry = self.catalog["targets"][target.pk]
        candidates = entry["actions"]
        if objective:
            candidates = [pk for pk in candidates if objective.pk in self.catalog["actions"][pk]]
            if objective.pk not in entry["objectives"]:
                candidates = []
        if not candidates or (action and action.pk not in candidates):
            self.add_error("target", "Selecione uma meta compatível com os filtros.")
        else:
            self.context_action = action or self.fields["action"].queryset.get(pk=candidates[0])
        return data


class RiskTimingForm(forms.ModelForm):
    class Meta:
        model = Risk
        fields = [
            "occurrence_timing",
            "exposure_start_date",
            "exposure_end_date",
            "trigger_description",
        ]
        labels = {
            "occurrence_timing": "Quando o risco pode ocorrer?",
            "exposure_start_date": "Início do período",
            "exposure_end_date": "Fim do período",
            "trigger_description": "Marco, sinal ou condição de ocorrência (opcional)",
        }
        widgets = {
            "occurrence_timing": forms.Select(attrs={"data-occurrence-timing": "true"}),
            "exposure_start_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "exposure_end_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "trigger_description": forms.Textarea(attrs={"rows": 2}),
        }

    def clean(self):
        return validate_risk_timing(self, super().clean())


class RiskIdentityForm(TargetRiskForm):
    class Meta:
        model = Risk
        fields = ["target", "title", "cause", "occurrence_timing"]
        labels = {
            "title": "Risco identificado",
            "cause": "Causa",
            "occurrence_timing": "Momento em que pode ocorrer",
        }
        widgets = {"cause": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.action_id:
            self.set_target_plans([self.instance.action.artifact.plan_id])


class RiskAssessmentForm(forms.ModelForm):
    class Meta:
        model = RiskAssessment
        fields = ["assessment_type", "probability", "impact", "notes"]
        labels = {
            "assessment_type": "Tipo de avaliação",
            "probability": "Probabilidade (1 a 5)",
            "impact": "Impacto (1 a 5)",
            "notes": "Justificativa da avaliação",
        }
        widgets = {
            "probability": forms.NumberInput(attrs={"min": 1, "max": 5}),
            "impact": forms.NumberInput(attrs={"min": 1, "max": 5}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def clean(self):
        cleaned_data = super().clean()
        for field in ["probability", "impact"]:
            value = cleaned_data.get(field)
            if value is not None and not 1 <= value <= 5:
                self.add_error(field, "Informe um valor entre 1 e 5.")
        return cleaned_data


class RiskTreatmentForm(forms.ModelForm):
    class Meta:
        model = RiskTreatment
        fields = ["decision", "justification", "responsible", "preventive_measure", "contingency_measure"]
        labels = {
            "decision": "Resposta ao risco",
            "justification": "Justificativa",
            "responsible": "Responsável pelo tratamento",
            "preventive_measure": "Medida preventiva",
            "contingency_measure": "Medida de contingência",
        }
        widgets = {
            "justification": forms.Textarea(attrs={"rows": 2}),
            "preventive_measure": forms.Textarea(attrs={"rows": 2}),
            "contingency_measure": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["decision"].choices = RiskTreatment.Decision.choices
        self.fields["responsible"].queryset = get_user_model().objects.filter(is_active=True).order_by("username")

    def clean(self):
        data = super().clean()
        return validate_treatment_measures(self, data, data.get("decision"))


class RiskMaterializationForm(forms.ModelForm):
    class Meta:
        model = RiskMaterialization
        fields = ["occurred_on", "description", "actual_impact", "measure_source", "actions_taken", "provision_responsible", "evidence_reference", "evidence_attachment"]
        labels = {
            "occurred_on": "Data em que ocorreu (registro posterior)",
            "description": "O que ocorreu",
            "actual_impact": "Impacto ocorrido",
            "actions_taken": "Providências adotadas",
            "provision_responsible": "Responsável pela providência",
            "measure_source": "Qual providência foi adotada?",
            "evidence_reference": "Referência da evidência",
            "evidence_attachment": "Anexo da evidência do risco (opcional)",
        }
        widgets = {
            "occurred_on": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 2}),
            "actual_impact": forms.Textarea(attrs={"rows": 2}),
            "actions_taken": forms.Textarea(attrs={"rows": 2}),
            "measure_source": forms.RadioSelect,
        }

    def __init__(self, *args, action=None, risk=None, **kwargs):
        self.action = action
        self.risk = risk
        super().__init__(*args, **kwargs)
        self.fields["actions_taken"].required = True
        self.fields["occurred_on"].help_text = "Preencha somente depois que o risco tiver se materializado."
        self.fields["measure_source"].required = False
        self.fields["measure_source"].choices = RiskMaterialization.MeasureSource.choices
        risk = self.instance.risk if self.instance.pk else self.risk
        if risk is not None and risk.expected_occurrence_date:
            expected_date = risk.expected_occurrence_date
            self.fields["occurred_on"].widget.attrs["min"] = expected_date.isoformat()
            self.fields["occurred_on"].help_text = (
                f"A data deve ser igual ou posterior a {expected_date:%d/%m/%Y}."
            )
            if not self.instance.pk:
                self.fields["occurred_on"].initial = expected_date

    def clean(self):
        cleaned_data = super().clean()
        if not self.instance.pk and self.action is not None and not self.action.can_materialize_risks:
            raise forms.ValidationError("Só é possível materializar um risco com plano de ação em andamento.")
        risk = self.instance.risk if self.instance.pk else self.risk
        occurred_on = cleaned_data.get("occurred_on")
        if risk is not None and risk.expected_occurrence_date and occurred_on and occurred_on < risk.expected_occurrence_date:
            self.add_error(
                "occurred_on",
                "A data da materialização não pode ser anterior à data prevista para a ocorrência do risco.",
            )
        return cleaned_data


class RiskAcceptanceForm(forms.ModelForm):
    class Meta:
        model = RiskAcceptance
        fields = [
            "authority",
            "decision",
            "justification",
            "remedial_actions",
            "remediation_responsible",
            "reevaluation_due_date",
        ]
        labels = {
            "authority": "Autoridade que decidiu sobre o aceite",
            "decision": "Decisão da autoridade",
            "justification": "Fundamentação da decisão",
            "remedial_actions": "Diligências saneadoras exigidas",
            "remediation_responsible": "Responsável pelas diligências",
            "reevaluation_due_date": "Prazo para reapresentação e nova avaliação",
        }
        widgets = {
            "justification": forms.Textarea(attrs={"rows": 2}),
            "remedial_actions": forms.Textarea(attrs={"rows": 3}),
            "reevaluation_due_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        active_users = get_user_model().objects.filter(is_active=True).order_by("username")
        self.fields["authority"].queryset = active_users
        self.fields["remediation_responsible"].queryset = active_users
        self.fields["authority"].help_text = "Pessoa com alçada que tomou a decisão formal sobre o risco."
        self.fields["remedial_actions"].help_text = "Informe o que deve ser corrigido, complementado ou comprovado antes da nova avaliação."
        self.fields["remediation_responsible"].help_text = "Pessoa encarregada de cumprir e comprovar as diligências."
        self.fields["reevaluation_due_date"].help_text = "Data-limite para reapresentar o caso; deixe em branco quando ainda não houver prazo definido."

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("decision") == RiskAcceptance.Decision.ACCEPTED_WITH_RESERVATIONS:
            if not cleaned_data.get("remedial_actions"):
                self.add_error("remedial_actions", "Informe as diligências saneadoras exigidas.")
            if not cleaned_data.get("remediation_responsible"):
                self.add_error("remediation_responsible", "Informe quem ficará responsável pelas diligências.")
        else:
            cleaned_data["remedial_actions"] = ""
            cleaned_data["remediation_responsible"] = None
            cleaned_data["reevaluation_due_date"] = None
        return cleaned_data


class RiskRemediationSubmissionForm(forms.ModelForm):
    class Meta:
        model = RiskRemediationSubmission
        fields = ["completion_summary", "evidence_reference"]
        labels = {
            "completion_summary": "Como as diligências foram cumpridas",
            "evidence_reference": "Evidência ou referência SEI",
        }
        widgets = {"completion_summary": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["completion_summary"].help_text = "Descreva o resultado e o que foi corrigido ou complementado."
        self.fields["evidence_reference"].help_text = "Informe processo, documento, link ou outra comprovação, quando houver."


class UserCreateForm(forms.Form):
    name = forms.CharField(label="Nome", max_length=150)
    email = forms.EmailField(label="E-mail", max_length=150)
    password = forms.CharField(label="Senha inicial", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    group = forms.ModelChoiceField(label="Perfil", queryset=Group.objects.order_by("name"), empty_label="Selecione o perfil")
    unit_name = forms.CharField(label="Setor", max_length=180)

    is_active = forms.TypedChoiceField(
        label="Situação",
        choices=[("1", "Ativo"), ("0", "Inativo")],
        coerce=lambda value: value == "1",
        initial="1",
    )

    def __init__(self, *args, user=None, **kwargs):
        """Sem `user` cadastra um usuário novo; com `user` edita o existente."""
        self.edited_user = user
        if user is not None:
            profile = getattr(user, "profile", None)
            kwargs.setdefault(
                "initial",
                {
                    "name": user.get_full_name(),
                    "email": user.email or user.username,
                    "group": user.groups.first(),
                    "unit_name": profile.unit.name if profile and profile.unit else "",
                    "is_active": "1" if user.is_active else "0",
                },
            )
        super().__init__(*args, **kwargs)
        self.fields["email"].help_text = "O e-mail também será o login do usuário."
        self.fields["unit_name"].help_text = "Digite para buscar. Se o setor não existir, ele será cadastrado com o que você digitar."
        self.fields["unit_name"].widget.attrs.update({"autocomplete": "off", "data-unit-input": ""})
        self.unit = None
        if user is None:
            del self.fields["is_active"]
        else:
            self.fields["password"].required = False
            self.fields["password"].label = "Nova senha"
            self.fields["password"].help_text = "Deixe em branco para manter a senha atual."

    def clean_name(self):
        return " ".join(self.cleaned_data["name"].split())

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        others = get_user_model().objects.all()
        if self.edited_user is not None:
            others = others.exclude(pk=self.edited_user.pk)
        if others.filter(username__iexact=email).exists() or others.filter(email__iexact=email).exists():
            raise forms.ValidationError("Já existe um usuário com este e-mail.")
        return email

    def clean_unit_name(self):
        name = " ".join(self.cleaned_data["unit_name"].split())
        self.unit = (
            OrganizationalUnit.objects.filter(name__iexact=name).first()
            or OrganizationalUnit.objects.filter(acronym__iexact=name).first()
        )
        if not self.unit and not Organization.objects.filter(active=True).exists():
            raise forms.ValidationError("Cadastre um órgão ativo antes de criar setores.")
        return name

    @transaction.atomic
    def save(self):
        data = self.cleaned_data
        unit = self.unit
        if not unit:
            organization = Organization.objects.filter(active=True).order_by("id").first()
            organ = OrganizationalUnit.objects.filter(
                organization=organization, unit_type=OrganizationalUnit.UnitType.ORGAN
            ).order_by("id").first()
            unit = OrganizationalUnit.objects.create(
                organization=organization,
                parent=organ,
                name=data["unit_name"],
                unit_type=OrganizationalUnit.UnitType.SECTOR,
            )
        first_name, _, last_name = data["name"].partition(" ")
        if self.edited_user is None:
            user = get_user_model().objects.create_user(
                username=data["email"],
                email=data["email"],
                password=data["password"],
                first_name=first_name,
                last_name=last_name,
            )
        else:
            user = self.edited_user
            user.username = user.email = data["email"]
            user.first_name, user.last_name = first_name, last_name
            user.is_active = data["is_active"]
            if data["password"]:
                user.set_password(data["password"])
            user.save()
        user.groups.set([data["group"]])
        UserProfile.objects.update_or_create(user=user, defaults={"unit": unit})
        return user


class ProfileForm(forms.Form):
    """Autoedição: o próprio usuário altera apenas nome, e-mail e senha."""

    name = forms.CharField(label="Nome", max_length=150)
    email = forms.EmailField(label="E-mail", max_length=150)
    password = forms.CharField(
        label="Nova senha",
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Deixe em branco para manter a senha atual.",
    )

    def __init__(self, *args, user, **kwargs):
        self.user = user
        kwargs.setdefault("initial", {"name": user.get_full_name(), "email": user.email or user.username})
        super().__init__(*args, **kwargs)
        self.fields["email"].help_text = "O e-mail também é o seu login."

    def clean_name(self):
        return " ".join(self.cleaned_data["name"].split())

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        others = get_user_model().objects.exclude(pk=self.user.pk)
        if others.filter(username__iexact=email).exists() or others.filter(email__iexact=email).exists():
            raise forms.ValidationError("Já existe um usuário com este e-mail.")
        return email

    def save(self):
        data = self.cleaned_data
        user = self.user
        user.username = user.email = data["email"]
        user.first_name, _, user.last_name = data["name"].partition(" ")
        if data["password"]:
            user.set_password(data["password"])
        user.save()
        return user


class GroupForm(forms.Form):
    name = forms.CharField(label="Nome do perfil", max_length=150)
    plans = forms.ModelMultipleChoiceField(
        queryset=Plan.objects.order_by("acronym"), required=False, label="Planos",
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, group=None, **kwargs):
        self.group = group
        if group is not None:
            kwargs.setdefault("initial", {"name": group.name, "plans": group.accessible_plans.all()})
        super().__init__(*args, **kwargs)

    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        others = Group.objects.all()
        if self.group is not None:
            others = others.exclude(pk=self.group.pk)
        if others.filter(name__iexact=name).exists():
            raise forms.ValidationError("Já existe um perfil com este nome.")
        return name


class RiskSelectionField(forms.ModelChoiceField):
    def to_python(self, value):
        if value == "NOVO":
            return "NOVO"
        return super().to_python(value)


class ActivityRiskReportForm(forms.Form):
    risk = RiskSelectionField(queryset=Risk.objects.none(), required=False, label="Qual risco?", empty_label="Selecione um risco")
    materialized = forms.ChoiceField(label="O risco se materializou?", required=False, choices=(("", "Selecione"), ("SIM", "Sim"), ("NAO", "Não")))

    edit_materialization = forms.BooleanField(required=False, label="Atualizar o registro desta ocorrência")

    def __init__(self, *args, risks, can_create=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["risk"].queryset = risks
        self.fields["risk"].label_from_instance = lambda risk: risk.title
        self.fields["risk"].choices = [
            ("", "Selecione um risco"),
            *([("NOVO", "Cadastrar risco não previsto")] if can_create else []),
            *((str(risk.pk), risk.title) for risk in risks),
        ]
        if not can_create:
            self.fields["risk"].empty_label = "Selecione um risco"

    def clean(self):
        data = super().clean()
        risk = data.get("risk")
        if data.get("materialized") not in ("SIM", "NAO"):
            self.add_error("materialized", "Selecione Sim ou Não para registrar o acompanhamento do risco.")
        if data.get("materialized") == "SIM" and risk is None:
            self.add_error("risk", "Selecione um risco previsto ou cadastre um risco não previsto.")
        if data.get("materialized") == "NAO" and risk == "NOVO":
            self.add_error("risk", "Para registrar um risco não previsto, selecione Sim.")
        return data


class UnforeseenActivityRiskForm(ActivityRiskForm):
    occurred_on = forms.DateField(label="Data em que ocorreu", widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))
    actual_impact = forms.CharField(label="Impacto ocorrido", widget=forms.Textarea(attrs={"rows": 2}))
    actions_taken = forms.CharField(label="Providências adotadas", widget=forms.Textarea(attrs={"rows": 2}))

    class Meta(ActivityRiskForm.Meta):
        fields = [field for field in ActivityRiskForm.Meta.fields if field not in ("status", "preventive_measure", "occurrence_timing", "exposure_start_date", "exposure_end_date", "trigger_description")]

    def __init__(self, *args, **kwargs):
        TargetRiskForm.__init__(self, *args, **kwargs)
        self.fields["treatment_responsible"].label = "Responsável pela providência"
        self.fields["treatment_responsible"].queryset = get_user_model().objects.filter(is_active=True).order_by("username")
        self.order_fields(["title", "cause", "occurred_on", "probability", "impact", "actual_impact", "treatment", "treatment_responsible", "actions_taken", "contingency_measure"])


class QuarterlyReportForm(forms.Form):
    plan = forms.ModelChoiceField(queryset=None, label="Plano")
    unit = forms.ModelChoiceField(queryset=OrganizationalUnit.objects.none(), label="Setor")
    year = forms.IntegerField(label="Ano", min_value=2000, max_value=9999)
    quarter = forms.TypedChoiceField(label="Trimestre", coerce=int, choices=((1, "1º trimestre · janeiro a março"), (2, "2º trimestre · abril a junho"), (3, "3º trimestre · julho a setembro"), (4, "4º trimestre · outubro a dezembro")))

    def __init__(self, *args, units, plans=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["plan"].queryset = plans if plans is not None else Plan.objects.filter(active=True).order_by("acronym")
        self.fields["unit"].queryset = units

    def clean(self):
        import calendar
        from datetime import date
        from django.utils import timezone
        data = super().clean()
        year, quarter, plan = data.get("year"), data.get("quarter"), data.get("plan")
        if year and quarter:
            month = (quarter - 1) * 3 + 1
            start = date(year, month, 1)
            end = date(year, month + 2, calendar.monthrange(year, month + 2)[1])
            if start > timezone.localdate():
                self.add_error("quarter", "Selecione um trimestre que já tenha iniciado.")
            if plan and (end < plan.start_date or start > plan.end_date):
                self.add_error("year", "O período precisa estar dentro da vigência do plano.")
        return data

