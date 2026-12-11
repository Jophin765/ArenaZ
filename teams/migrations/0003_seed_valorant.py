from django.db import migrations


def add_valorant(apps, schema_editor):
    Game = apps.get_model('teams', 'Game')
    Game.objects.get_or_create(name='Valorant', defaults={'team_size': 5})


class Migration(migrations.Migration):
    dependencies = [
        ('teams', '0002_seed_games'),
    ]

    operations = [
        migrations.RunPython(add_valorant, migrations.RunPython.noop),
    ]
