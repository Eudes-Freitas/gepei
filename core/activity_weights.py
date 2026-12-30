def distribute_weights(weights, total):
    """Distribui pontos inteiros proporcionalmente, reservando ao menos um por atividade."""
    if not len(weights) <= total <= 100:
        raise ValueError("Não há pontos suficientes para reservar 1% por atividade.")
    assigned = [1] * len(weights)
    weight_sum = sum(weights)
    for _ in range(total - len(weights)):
        # O maior déficit recebe o próximo ponto. Empates seguem a ordem das atividades.
        index = max(range(len(weights)), key=lambda i: weights[i] * total - assigned[i] * weight_sum)
        assigned[index] += 1
    return assigned


def split_equally(count):
    """Divide 100% em cotas inteiras iguais; o resto vai, ponto a ponto, para as primeiras."""
    base, extra = divmod(100, count)
    return [base + (index < extra) for index in range(count)]


def sector_weights(action, activities):
    """Cota de cada setor vinculado à ação e as atividades que a consomem.

    O coordenador vem primeiro e responde pelas atividades sem setor vinculado válido.
    """
    units = {action.coordinating_unit_id: action.coordinating_unit}
    for unit in action.participating_units.order_by("name", "pk"):
        units.setdefault(unit.pk, unit)
    rows = {
        pk: {"unit": unit, "quota": quota, "activities": []}
        for (pk, unit), quota in zip(units.items(), split_equally(len(units)))
    }
    for activity in activities:
        unit_id = activity.execution_unit_id if activity.execution_unit_id in rows else action.coordinating_unit_id
        rows[unit_id]["activities"].append(activity)
    for row in rows.values():
        row["allocated"] = sum(activity.weight for activity in row["activities"])
        row["remaining"] = row["quota"] - row["allocated"]
    return rows
