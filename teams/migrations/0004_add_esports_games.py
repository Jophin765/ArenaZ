from django.db import migrations


def add_games(apps, schema_editor):
    Game = apps.get_model('teams', 'Game')
    for name, size in (
        ('Apex Legends', 3),
        ('Counter-Strike 2', 5),
        ('Dota 2', 5),
        ('Rocket League', 3),
        ('Overwatch', 5),
        ('Street Fighter', 1),
    ):
        Game.objects.get_or_create(name=name, defaults={'team_size': size})


class Migration(migrations.Migration):
    dependencies = [
        ('teams', '0003_seed_valorant'),
    ]

    operations = [
        migrations.RunPython(add_games, migrations.RunPython.noop),
    ]
