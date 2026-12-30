"""First-boot studio floor. Safe to run twice."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from tortoise import Tortoise

from liz_x.auth import hash_password
from liz_x.models import (
    Appointment,
    AppointmentStatus,
    Order,
    OrderItem,
    OrderStatus,
    Product,
    ProductEvent,
    ProductLog,
    Role,
    Service,
    User,
)
from liz_x.ops import unique_slug
from liz_x.studio import STUDIO
from liz_x.utils.tortoise_conf import TORTOISE_ORM

LAGOS = ZoneInfo("Africa/Lagos")
ADDRESS = STUDIO["address"]

PEOPLE = [
    {
        "email": "ada@lizx.studio",
        "name": "Adaeze Okonkwo",
        "title": "Founder",
        "role": Role.SUPERADMIN,
        "bookable": True,
        "password": "chair-ada",
        "phone": "08030000141",
    },
    {
        "email": "nneka@lizx.studio",
        "name": "Nneka Bassey",
        "title": "Floor manager",
        "role": Role.MANAGER,
        "bookable": True,
        "password": "chair-nneka",
        "phone": "08030000142",
    },
    {
        "email": "chichi@lizx.studio",
        "name": "Chichi Eze",
        "title": "Stylist",
        "role": Role.EMPLOYEE,
        "bookable": True,
        "password": "chair-chichi",
        "phone": "08030000143",
    },
    {
        "email": "amaka@lizx.studio",
        "name": "Amaka Cole",
        "title": None,
        "role": Role.CUSTOMER,
        "bookable": False,
        "password": "chair-amaka",
        "phone": "08030000144",
    },
]

PRODUCTS = [
    ("Body wave 18\" frontal", "Wigs", 85000, 4, "HD lace, pre-plucked, 180% density. Styled before it leaves."),
    ("Bone straight 22\" closure unit", "Wigs", 98000, 3, "Middle part, bleached knots, ready for a melt."),
    ("Pixie crop unit", "Wigs", 42000, 5, "A short cut that does not ask for a whole morning."),
    ("Curly bob 12\"", "Wigs", 56000, 2, "Defined curl, shoulder-grazing. Two left on the floor."),
    ("Melting spray", "Cosmetics", 8500, 18, "The one the installers actually reach for."),
    ("Edge control, unscented", "Cosmetics", 4500, 22, "No perfume. Holds a laid edge through humidity."),
    ("Nude gloss trio", "Cosmetics", 12000, 11, "Three finishes: veil, copper, and night."),
    ("Wig care kit", "Kits", 18000, 8, "Shampoo, conditioner, oil, and a wide-tooth comb."),
    ("Install kit", "Kits", 15000, 6, "Elastic, melt band, clips, and a rat-tail comb."),
    ("Cluster lash kit", "Lashes", 9500, 9, "For a fill between full sets."),
    ("Cuticle oil", "Nails", 3500, 20, "A small bottle. Used after every gel set."),
    ("Soft gel nail kit", "Nails", 16000, 7, "Tips, gel, and a lamp-safe top coat."),
]

SERVICES = [
    ("Frontal wig install", "Install", 35000, 150, "Cut, melt, and style. Bring the unit, or buy one upstairs."),
    ("Closure install", "Install", 25000, 120, "A closure seat. Leave with the hairline finished."),
    ("Wig revamp", "Revamp", 15000, 90, "Wash, condition, and restyle a unit you already own."),
    ("Silk press", "Hair", 18000, 120, "From wash to a glass finish. No rushing the ends."),
    ("Knotless braids, medium", "Hair", 45000, 300, "Medium parts. Book the long chair, not a lunch break."),
    ("Classic lash set", "Lashes", 20000, 90, "A natural fan. Mapping is included."),
    ("Lash fill", "Lashes", 14000, 60, "Within three weeks of a full set."),
    ("Gel manicure", "Nails", 8000, 60, "Shape, cuticle, and a single colour."),
    ("Soft gel full set", "Nails", 18000, 90, "Length and a finish that survives the week."),
    ("Luxury pedicure", "Nails", 12000, 75, "Soak, file, and a quiet half hour."),
    ("Bridal glam", "Hair", 55000, 180, "Hair and face for the morning of. A trial is a separate chair."),
]


async def seed_if_needed() -> None:
    if await Product.all().count():
        return
    people = {}
    for row in PEOPLE:
        user = await User.create(
            email=row["email"],
            name=row["name"],
            title=row["title"],
            phone=row["phone"],
            role=row["role"],
            bookable=row["bookable"],
            password_hash=hash_password(row["password"]),
        )
        people[row["email"]] = user
    for name, category, price, stock, description in PRODUCTS:
        product = await Product.create(
            name=name,
            slug=await unique_slug(Product, name),
            category=category,
            price=price,
            stock=stock,
            description=description,
            location=ADDRESS,
        )
        await ProductLog.create(
            event=ProductEvent.ADD,
            product=product,
            quantity=stock,
            note="Opening floor",
            actor=people["ada@lizx.studio"],
        )
    services = {}
    for name, category, price, minutes, description in SERVICES:
        service = await Service.create(
            name=name,
            slug=await unique_slug(Service, name),
            category=category,
            price=price,
            duration_minutes=minutes,
            description=description,
            location=ADDRESS,
        )
        services[name] = service
    amaka = people["amaka@lizx.studio"]
    chichi = people["chichi@lizx.studio"]
    starts = _next_demo_chair()
    install = services["Frontal wig install"]
    await Appointment.create(
        user=amaka,
        service=install,
        staff=chichi,
        customer_name=amaka.name,
        email=amaka.email,
        phone=amaka.phone or "",
        starts_at=starts,
        duration_minutes=install.duration_minutes,
        status=AppointmentStatus.CONFIRMED,
        notes="Bring the body wave if it is ready.",
        calendar_token="seed-amaka-chair",
    )
    order = await Order.create(
        reference="lizx_opening",
        user=amaka,
        customer_name=amaka.name,
        email=amaka.email,
        phone=amaka.phone or "",
        status=OrderStatus.FULFILLED,
        total=8500,
        note="Collected at the desk",
        demo=True,
        paid_at=datetime.now(timezone.utc) - timedelta(days=2),
        created_at=datetime.now(timezone.utc) - timedelta(days=2),
    )
    await OrderItem.create(
        order=order,
        kind="product",
        name="Melting spray",
        quantity=1,
        unit_price=8500,
    )


def _next_demo_chair() -> datetime:
    """A confirmed chair inside the next day, so the 24h reminder has something to say."""
    now = datetime.now(LAGOS)
    for offset in range(1, 8):
        day = (now + timedelta(days=offset)).date()
        # Tuesday is 1. Prefer the next open morning.
        if day.weekday() == 0:
            continue
        start = datetime.combine(day, datetime.min.time(), tzinfo=LAGOS).replace(hour=10)
        if start - now < timedelta(hours=26):
            return start.astimezone(timezone.utc)
    fallback = now + timedelta(hours=20)
    return fallback.astimezone(timezone.utc)


async def init_and_seed() -> None:
    await Tortoise.init(config=TORTOISE_ORM)
    await Tortoise.generate_schemas()
    await seed_if_needed()
    await Tortoise.close_connections()


if __name__ == "__main__":
    import asyncio

    asyncio.run(init_and_seed())
