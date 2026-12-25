from django.db import migrations


def sync_hr_admin_permissions(apps, schema_editor):
    from apps.permissions.services import seed_rbac_defaults

    seed_rbac_defaults()


class Migration(migrations.Migration):
    dependencies = [
        ("permissions", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(sync_hr_admin_permissions, reverse_code=migrations.RunPython.noop),
    ]
