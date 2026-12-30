from tortoise import migrations
from tortoise.migrations import operations as ops
from src.liz_x.validators import ProductEvent
from tortoise.fields.base import OnDelete
from uuid import uuid4
from tortoise import fields

class Migration(migrations.Migration):
    initial = True

    operations = [
        ops.CreateModel(
            name='CasbinRule',
            fields=[
                ('id', fields.IntField(generated=True, primary_key=True, unique=True, db_index=True)),
                ('ptype', fields.CharField(max_length=255)),
                ('v0', fields.CharField(null=True, max_length=255)),
                ('v1', fields.CharField(null=True, max_length=255)),
                ('v2', fields.CharField(null=True, max_length=255)),
                ('v3', fields.CharField(null=True, max_length=255)),
                ('v4', fields.CharField(null=True, max_length=255)),
                ('v5', fields.CharField(null=True, max_length=255)),
            ],
            options={'table': 'casbin_rule', 'app': 'models', 'pk_attr': 'id'},
            bases=['Model'],
        ),
        ops.CreateModel(
            name='Product',
            fields=[
                ('id', fields.UUIDField(primary_key=True, default=uuid4, unique=True, db_index=True)),
                ('name', fields.CharField(db_index=True, max_length=255)),
                ('price', fields.FloatField(db_index=True)),
                ('stock', fields.IntField()),
                ('date', fields.DatetimeField(auto_now=False, auto_now_add=True)),
                ('last_updated', fields.DatetimeField(auto_now=True, auto_now_add=False)),
            ],
            options={'table': 'products', 'app': 'models', 'pk_attr': 'id'},
            bases=['Model'],
        ),
        ops.CreateModel(
            name='ProductLog',
            fields=[
                ('id', fields.UUIDField(primary_key=True, default=uuid4, unique=True, db_index=True)),
                ('event', fields.CharEnumField(description='Tracks product movements, sales, updates etc.', enum_type=ProductEvent, max_length=6)),
                ('product', fields.ForeignKeyField('models.Product', source_field='product_id', db_constraint=True, to_field='id', related_name='logs', on_delete=OnDelete.CASCADE)),
                ('date', fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={'table': 'product_logs', 'app': 'models', 'pk_attr': 'id'},
            bases=['Model'],
        ),
    ]
