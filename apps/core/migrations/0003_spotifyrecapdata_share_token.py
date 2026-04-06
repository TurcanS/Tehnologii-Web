import uuid
from django.db import migrations, models


def populate_share_tokens(apps, schema_editor):
    SpotifyRecapData = apps.get_model('core', 'SpotifyRecapData')
    for row in SpotifyRecapData.objects.all():
        row.share_token = uuid.uuid4()
        row.save(update_fields=['share_token'])


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0002_remove_spotifyconnection_spotify_username_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='spotifyrecapdata',
            name='share_token',
            field=models.UUIDField(null=True, editable=False),
        ),
        migrations.RunPython(populate_share_tokens, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='spotifyrecapdata',
            name='share_token',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
    ]
