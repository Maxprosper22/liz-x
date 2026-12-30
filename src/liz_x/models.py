"""Studio tables. Money is whole naira. Times are timezone-aware UTC."""

from enum import Enum
from uuid import uuid4

from tortoise import fields
from tortoise.models import Model


class Role(str, Enum):
    CUSTOMER = "customer"
    EMPLOYEE = "employee"
    MANAGER = "manager"
    SUPERADMIN = "superadmin"


class ProductEvent(str, Enum):
    ADD = "add"
    SALE = "sale"
    UPDATE = "update"
    DELETE = "delete"


class OrderStatus(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"
    FAILED = "failed"


class AppointmentStatus(str, Enum):
    REQUESTED = "requested"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


class User(Model):
    id = fields.UUIDField(primary_key=True, default=uuid4)
    email = fields.CharField(max_length=255, unique=True, db_index=True)
    name = fields.CharField(max_length=120)
    phone = fields.CharField(max_length=40, null=True)
    title = fields.CharField(max_length=80, null=True)
    password_hash = fields.CharField(max_length=255)
    role = fields.CharEnumField(Role, default=Role.CUSTOMER, max_length=20)
    bookable = fields.BooleanField(default=False)
    active = fields.BooleanField(default=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "users"


class Product(Model):
    id = fields.UUIDField(primary_key=True, default=uuid4)
    name = fields.CharField(max_length=255, db_index=True)
    slug = fields.CharField(max_length=280, unique=True)
    description = fields.TextField(default="")
    category = fields.CharField(max_length=40, db_index=True)
    price = fields.IntField(db_index=True)
    stock = fields.IntField()
    location = fields.CharField(max_length=160, null=True)
    active = fields.BooleanField(default=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "products"


class ProductLog(Model):
    id = fields.UUIDField(primary_key=True, default=uuid4)
    event = fields.CharEnumField(ProductEvent, max_length=12)
    product = fields.ForeignKeyField(
        "models.Product", related_name="logs", on_delete=fields.CASCADE
    )
    quantity = fields.IntField(null=True)
    note = fields.CharField(max_length=255, null=True)
    actor = fields.ForeignKeyField(
        "models.User", related_name="product_logs", null=True, on_delete=fields.SET_NULL
    )
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "product_logs"


class Service(Model):
    id = fields.UUIDField(primary_key=True, default=uuid4)
    name = fields.CharField(max_length=255, db_index=True)
    slug = fields.CharField(max_length=280, unique=True)
    description = fields.TextField(default="")
    category = fields.CharField(max_length=40, db_index=True)
    price = fields.IntField(db_index=True)
    duration_minutes = fields.IntField()
    location = fields.CharField(max_length=160, null=True)
    active = fields.BooleanField(default=True)

    class Meta:
        table = "services"


class Cart(Model):
    id = fields.UUIDField(primary_key=True, default=uuid4)
    user = fields.ForeignKeyField(
        "models.User", related_name="carts", null=True, on_delete=fields.CASCADE
    )
    session_key = fields.CharField(max_length=80, unique=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "carts"


class CartItem(Model):
    id = fields.UUIDField(primary_key=True, default=uuid4)
    cart = fields.ForeignKeyField(
        "models.Cart", related_name="items", on_delete=fields.CASCADE
    )
    product = fields.ForeignKeyField(
        "models.Product", related_name="cart_items", null=True, on_delete=fields.CASCADE
    )
    service = fields.ForeignKeyField(
        "models.Service", related_name="cart_items", null=True, on_delete=fields.CASCADE
    )
    quantity = fields.IntField(default=1)

    class Meta:
        table = "cart_items"


class Order(Model):
    id = fields.UUIDField(primary_key=True, default=uuid4)
    reference = fields.CharField(max_length=40, unique=True, db_index=True)
    user = fields.ForeignKeyField(
        "models.User", related_name="orders", null=True, on_delete=fields.SET_NULL
    )
    customer_name = fields.CharField(max_length=120)
    email = fields.CharField(max_length=255)
    phone = fields.CharField(max_length=40)
    status = fields.CharEnumField(OrderStatus, default=OrderStatus.PENDING, max_length=20)
    total = fields.IntField()
    note = fields.TextField(null=True)
    paystack_access = fields.CharField(max_length=120, null=True)
    demo = fields.BooleanField(default=False)
    created_at = fields.DatetimeField(auto_now_add=True)
    paid_at = fields.DatetimeField(null=True)

    class Meta:
        table = "orders"


class OrderItem(Model):
    id = fields.UUIDField(primary_key=True, default=uuid4)
    order = fields.ForeignKeyField(
        "models.Order", related_name="items", on_delete=fields.CASCADE
    )
    kind = fields.CharField(max_length=16)
    ref_id = fields.UUIDField(null=True)
    name = fields.CharField(max_length=255)
    quantity = fields.IntField()
    unit_price = fields.IntField()

    class Meta:
        table = "order_items"


class Appointment(Model):
    id = fields.UUIDField(primary_key=True, default=uuid4)
    user = fields.ForeignKeyField(
        "models.User", related_name="appointments", null=True, on_delete=fields.SET_NULL
    )
    service = fields.ForeignKeyField(
        "models.Service", related_name="appointments", on_delete=fields.RESTRICT
    )
    staff = fields.ForeignKeyField(
        "models.User", related_name="chairs", null=True, on_delete=fields.SET_NULL
    )
    customer_name = fields.CharField(max_length=120)
    email = fields.CharField(max_length=255)
    phone = fields.CharField(max_length=40)
    starts_at = fields.DatetimeField(db_index=True)
    duration_minutes = fields.IntField()
    status = fields.CharEnumField(
        AppointmentStatus, default=AppointmentStatus.REQUESTED, max_length=20
    )
    notes = fields.TextField(null=True)
    calendar_token = fields.CharField(max_length=80)
    reminder_24h_sent = fields.BooleanField(default=False)
    reminder_2h_sent = fields.BooleanField(default=False)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "appointments"


class Reminder(Model):
    id = fields.UUIDField(primary_key=True, default=uuid4)
    appointment = fields.ForeignKeyField(
        "models.Appointment", related_name="reminders", on_delete=fields.CASCADE
    )
    kind = fields.CharField(max_length=8)
    message = fields.TextField()
    sent_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "reminders"
