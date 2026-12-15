import csv
from datetime import date
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import Indicator, StrategicTarget, Organization, OrganizationalUnit, Plan, PlanArtifact, StrategicAction
from core.pesp_alinea_data import ALINEAS, ORGAN_ALINEAS
from core.pesp_data import ACTIONS, OBJECTIVES


ORGANS = {
    "SESED": "Secretaria de Estado da Segurança Pública e da Defesa Social",
    "SEAP": "Secretaria de Estado da Administração Penitenciária",
    "PMRN": "Polícia Militar",
    "PCRN": "Polícia Civil",
    "PPRN": "Polícia Penal",
    "CBMRN": "Corpo de Bombeiros Militar",
    "PCIRN": "Polícia Científica",
    "SEMJIDH": "SEMJIDH",
    "COPDEC": "Coordenadoria Estadual de Proteção e Defesa Civil",
}


def load_targets(plan):
    path = Path(__file__).resolve().parents[2] / "metas_pesp.csv"
    with path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source, delimiter=";"):
            number = int(row["Meta"])
            axis, _ = PlanArtifact.objects.update_or_create(
                plan=plan, code=f"Eixo {row['Eixo']}", artifact_type=PlanArtifact.ArtifactType.AXIS,
                defaults={"title": row["Título do eixo"]},
            )
            # A ficha do indicador vincula a meta à Ação Estratégica, não às alíneas.
            actions = [
                PlanArtifact.objects.get(plan=plan, code=f"AE {int(code):02d}", artifact_type=PlanArtifact.ArtifactType.ACTION)
                for code in row["Ações estratégicas"].split(",")
            ]
            code = f"Meta {number:02d}"
            fields = {"artifact": actions[0], "action": None, "description": row["Enunciado"],
                      "unit_of_measure": row["Unidade"], "target_value": row["2031"], "reference_period": "2031"}
            target = StrategicTarget.objects.filter(artifact__plan=plan, code=code).order_by("pk").first()
            if target is None:
                target = StrategicTarget.objects.create(code=code, **fields)
            else:
                for field, value in fields.items():
                    setattr(target, field, value)
                target.save()
            period = row["Período da base"]
            base_year = 2024 if number == 10 else int(period)
            projections = {str(year): row[str(year)].replace(",", ".") or None for year in range(2022, 2032)}
            lower = number in {1, 2, 3, 4, 5, 6, 7, 9, 17, 18}
            reference = {
                "mode": "published_year", "baseline_period": period, "baseline_date": f"{base_year}-12-31",
                "baseline_text": row["Linha de base"], "baseline_value": row["Linha de base"].replace(",", "."),
                "final_value": projections["2031"], "unit": row["Unidade"], "projections": projections,
                "source": f"METAS INDICADORES PESP.pdf, p. {row['Página do plano']}",
            }
            indicator, _ = Indicator.objects.update_or_create(
                code=f"PESP {number:02d}",
                defaults={"name": row["Indicador"], "baseline": row["Linha de base"],
                          "unit_of_measure": row["Unidade"], "reference_parameters": reference,
                          "direction": Indicator.Direction.LOWER_IS_BETTER if lower else Indicator.Direction.HIGHER_IS_BETTER},
            )
            indicator.artifacts.set([axis, *actions])
            indicator.targets.set([target])


class Command(BaseCommand):
    help = "Cadastra ações, alíneas e órgãos das matrizes do PESP/RN 2022–2031."

    @transaction.atomic
    def handle(self, *args, **options):
        plan, _ = Plan.objects.get_or_create(
            acronym="PESP", plan_type=Plan.PlanType.PESP,
            defaults={
                "name": "Plano Estadual de Segurança Pública e Defesa Social do RN",
                "start_date": date(2022, 1, 1),
                "end_date": date(2031, 12, 31),
            },
        )
        government, _ = Organization.objects.get_or_create(
            acronym="GOV-RN", defaults={"name": "Governo do Estado do Rio Grande do Norte"},
        )
        units = {}
        for code, name in ORGANS.items():
            units[code], _ = OrganizationalUnit.objects.get_or_create(
                exclusive_plan=plan, acronym=code,
                defaults={"organization": government, "name": name, "unit_type": OrganizationalUnit.UnitType.SECTOR},
            )
        references = {}
        for code, description in OBJECTIVES.items():
            description = description[0].upper() + description[1:]
            title = description if len(description) <= 255 else description[:252].rsplit(" ", 1)[0] + "…"
            reference, _ = PlanArtifact.objects.get_or_create(
                plan=plan, code=f"OE {code}",
                defaults={"artifact_type": PlanArtifact.ArtifactType.REFERENCE, "title": title, "description": description},
            )
            if reference.artifact_type == PlanArtifact.ArtifactType.OBJECTIVE:
                reference.artifact_type = PlanArtifact.ArtifactType.REFERENCE
                reference.save(update_fields=["artifact_type"])
            references[code] = reference

        for number, title, organs, reference_codes, _ in ACTIONS:
            code = f"AE {number:02d}"
            item, _ = PlanArtifact.objects.get_or_create(
                plan=plan, code=code, artifact_type=PlanArtifact.ArtifactType.ACTION,
                defaults={"title": title},
            )
            # Mantém os registros agregados de cargas anteriores para seus vínculos históricos.
            StrategicAction.objects.filter(artifact__plan=plan, code=code).update(is_execution_item=False)
            for letter, description in ALINEAS[number].items():
                assigned = [units[org] for org, letters in ORGAN_ALINEAS[number].items() if letter in letters]
                action, _ = StrategicAction.objects.get_or_create(
                    artifact__plan=plan, code=f"{code}.{letter}",
                    defaults={
                        "artifact": item,
                        "title": description if len(description) <= 255 else description[:252].rsplit(" ", 1)[0] + "…",
                        "description": description,
                        "coordinating_unit": assigned[0],
                    },
                )
                action.participating_units.add(*(org for org in assigned if org.pk != action.coordinating_unit_id))
                action.related_objectives.add(*(references[ref] for ref in reference_codes))
        load_targets(plan)
        self.stdout.write(self.style.SUCCESS(
            f"PESP cadastrado com {len(units)} órgãos, {len(ACTIONS)} ações e {sum(map(len, ALINEAS.values()))} alíneas."
        ))
