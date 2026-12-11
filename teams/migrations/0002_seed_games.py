from django.db import migrations


def add_games(apps, schema_editor):
    Game = apps.get_model('teams', 'Game')
    for name, size in (
        ('PUBG', 4),
        ('Call of Duty', 4),
        ('League of Legends', 5),
    ):
        Game.objects.get_or_create(name=name, defaults={'team_size': size})


class Migration(migrations.Migration):
    dependencies = [
        ('teams', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(add_games, migrations.RunPython.noop),
    ]
