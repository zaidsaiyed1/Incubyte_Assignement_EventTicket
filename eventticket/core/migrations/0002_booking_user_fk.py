import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RemoveField(
            model_name='booking',
            name='user_id',
        ),
        migrations.AddField(
            model_name='booking',
            name='user',
            field=models.ForeignKey(
                db_column='user_id',
                default=1,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='bookings',
                to=settings.AUTH_USER_MODEL,
            ),
            preserve_default=False,
        ),
    ]
