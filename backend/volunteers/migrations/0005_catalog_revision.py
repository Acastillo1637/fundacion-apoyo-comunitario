from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('volunteers', '0004_required_skill_certificates')]
    operations = [
        migrations.AddField(model_name=model, name='revision', field=models.PositiveIntegerField(default=0, db_default=0))
        for model in ['documenttype', 'skill', 'profession']
    ]
