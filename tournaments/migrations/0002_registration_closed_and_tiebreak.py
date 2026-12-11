from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('tournaments', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='tournament',
            name='status',
            field=models.CharField(
                choices=[
                    ('draft', 'Draft'),
                    ('registration_open', 'Registration Open'),
                    ('registration_closed', 'Registration Closed'),
                    ('ongoing', 'Ongoing'),
                    ('completed', 'Completed'),
                ],
                default='draft',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='match',
            name='tiebreak_note',
            field=models.CharField(blank=True, max_length=200),
        ),
    ]
