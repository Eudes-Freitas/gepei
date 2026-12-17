from django.db import migrations

from core.pesp_targets import load_targets


def load_existing_pesp_targets(apps, schema_editor):
    using = schema_editor.connection.alias
    plans = apps.get_model("core", "Plan").objects.using(using)
    for plan_id in plans.filter(acronym="PESP", plan_type="PESP").values_list("pk", flat=True):
        load_targets(apps, plan_id, using)


class Migration(migrations.Migration):
    dependencies = [("core", "0063_risk_activity_nullable_add_target")]

    operations = [
        migrations.RunPython(load_existing_pesp_targets, migrations.RunPython.noop),
    ]
