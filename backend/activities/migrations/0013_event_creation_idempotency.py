from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('activities', '0012_eventposition_required_professions_and_more')]
    operations = [
        migrations.AddField(model_name='event', name='creation_key',
            field=models.UUIDField(blank=True, editable=False, null=True, unique=True)),
        migrations.AddField(model_name='event', name='creation_fingerprint',
            field=models.CharField(blank=True, default='', db_default='', editable=False, max_length=64)),
    ]
