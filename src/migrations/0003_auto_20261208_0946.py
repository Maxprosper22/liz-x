from tortoise import migrations
from tortoise.migrations import operations as ops
from uuid import uuid4
from tortoise import fields

class Migration(migrations.Migration):
    dependencies = [('models', '0002_auto_20260921_0135')]

    initial = False

    operations = [
        ops.CreateModel(
            name='Service',
            fields=[
                ('id', fields.UUIDField(primary_key=True, default=uuid4, unique=True, db_index=True)),
                ('name', fields.CharField(db_index=True, max_length=255)),
                ('description', fields.TextField(unique=False)),
                ('price', fields.FloatField(db_index=True)),
                ('estimated_duration', fields.TimeDeltaField()),
                ('location', fields.TextField(unique=False)),
            ],
            options={'table': 'services', 'app': 'models', 'pk_attr': 'id'},
            bases=['Model'],
        ),
    ]
