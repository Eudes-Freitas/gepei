import csv
from pathlib import Path


def load_targets(apps, plan_id, using, *, refresh=False):
    artifacts = apps.get_model("core", "PlanArtifact").objects.using(using)
    targets = apps.get_model("core", "StrategicTarget").objects.using(using)
    indicators = apps.get_model("core", "Indicator").objects.using(using)
    action_ids = dict(
        artifacts.filter(plan_id=plan_id, artifact_type="ACAO").values_list("code", "pk")
    )
    save_axis = artifacts.update_or_create if refresh else artifacts.get_or_create
    save_indicator = indicators.update_or_create if refresh else indicators.get_or_create
    path = Path(__file__).with_name("metas_pesp.csv")
    with path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source, delimiter=";"):
            number = int(row["Meta"])
            action_codes = [f"AE {int(code):02d}" for code in row["Ações estratégicas"].split(",")]
            if not refresh and any(code not in action_ids for code in action_codes):
                continue
            actions = [action_ids[code] for code in action_codes]
            axis, _ = save_axis(
                plan_id=plan_id, code=f"Eixo {row['Eixo']}", artifact_type="EIXO",
                defaults={"title": row["Título do eixo"]},
            )
            code = f"Meta {number:02d}"
            fields = {"artifact_id": actions[0], "description": row["Enunciado"],
                      "unit_of_measure": row["Unidade"], "target_value": row["2031"], "reference_period": "2031"}
            target = targets.filter(artifact__plan_id=plan_id, code=code).order_by("pk").first()
            if target is None:
                target = targets.create(code=code, **fields)
            elif refresh:
                targets.filter(pk=target.pk).update(action_id=None, **fields)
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
            indicator, _ = save_indicator(
                code=f"PESP {number:02d}",
                defaults={"name": row["Indicador"], "baseline": row["Linha de base"],
                          "unit_of_measure": row["Unidade"], "reference_parameters": reference,
                          "direction": "MENOR_MELHOR" if lower else "MAIOR_MELHOR"},
            )
            if refresh:
                indicator.artifacts.set([axis.pk, *actions])
                indicator.targets.set([target.pk])
            else:
                indicator.artifacts.add(axis.pk, *actions)
                indicator.targets.add(target.pk)
