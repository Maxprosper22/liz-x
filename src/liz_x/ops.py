"""Cart, checkout, Paystack, and the chair book."""

import asyncio
import hashlib
import hmac
import json
import os
import re
import secrets
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from tortoise.expressions import Q

from liz_x.models import (
    Appointment,
    AppointmentStatus,
    Cart,
    CartItem,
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
from liz_x.serializers import order_out, product_out, service_out
from liz_x.studio import OPENING_HOURS, STUDIO

LAGOS = ZoneInfo("Africa/Lagos")
SLUG = re.compile(r"[^a-z0-9]+")
BUSY = (AppointmentStatus.REQUESTED, AppointmentStatus.CONFIRMED)


def slugify(name: str) -> str:
    slug = SLUG.sub("-", name.lower()).strip("-")
    return slug or "item"


async def unique_slug(model, name: str) -> str:
    base = slugify(name)
    slug = base
    n = 2
    while await model.filter(slug=slug).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


def session_key(request) -> str | None:
    header = request.headers.get("x-lizx-session")
    if header:
        return header.strip()[:80] or None
    cookie = request.cookies.get("lizx_sid")
    return cookie.strip()[:80] if cookie else None


async def ensure_cart(request, user: User | None) -> Cart:
    key = session_key(request)
    if user:
        cart = await Cart.get_or_none(user=user)
        guest = await Cart.get_or_none(session_key=key) if key else None
        if cart and guest and guest.id != cart.id:
            await _merge(cart, guest)
            return cart
        if guest and not cart:
            guest.user = user
            await guest.save()
            return guest
        if cart:
            return cart
        return await Cart.create(user=user, session_key=f"user-{user.id}")
    if not key:
        key = secrets.token_urlsafe(18)
    cart = await Cart.get_or_none(session_key=key)
    if cart:
        return cart
    return await Cart.create(session_key=key)


async def _merge(target: Cart, guest: Cart) -> None:
    items = await CartItem.filter(cart=guest)
    for item in items:
        await _add(target, item.product_id, item.service_id, item.quantity)
    await guest.delete()


async def _add(cart: Cart, product_id, service_id, quantity: int) -> None:
    if product_id:
        product = await Product.get_or_none(id=product_id, active=True)
        if not product:
            raise LookupError("That piece is not on the floor")
        if product.stock < 1:
            raise ValueError(f"{product.name} is out")
        existing = await CartItem.get_or_none(cart=cart, product=product)
        if existing:
            existing.quantity = min(product.stock, existing.quantity + quantity)
            await existing.save()
            return
        await CartItem.create(
            cart=cart, product=product, quantity=min(quantity, product.stock)
        )
        return
    if service_id:
        service = await Service.get_or_none(id=service_id, active=True)
        if not service:
            raise LookupError("That service is not on the menu")
        existing = await CartItem.get_or_none(cart=cart, service=service)
        if existing:
            existing.quantity = min(5, existing.quantity + quantity)
            await existing.save()
            return
        await CartItem.create(cart=cart, service=service, quantity=min(quantity, 5))
        return
    raise ValueError("Choose a product or a service")


async def add_to_cart(cart: Cart, product_id, service_id, quantity: int) -> None:
    if bool(product_id) == bool(service_id):
        raise ValueError("Choose a product or a service")
    await _add(cart, product_id, service_id, quantity)


async def dump_cart(cart: Cart) -> dict:
    items = await CartItem.filter(cart=cart).prefetch_related("product", "service")
    rows = []
    total = 0
    count = 0
    for item in items:
        if item.product_id:
            name = item.product.name
            price = item.product.price
            kind = "product"
            ref = str(item.product_id)
            stock = item.product.stock
        else:
            name = item.service.name
            price = item.service.price
            kind = "service"
            ref = str(item.service_id)
            stock = None
        line = price * item.quantity
        total += line
        count += item.quantity
        rows.append(
            {
                "id": str(item.id),
                "kind": kind,
                "ref_id": ref,
                "name": name,
                "quantity": item.quantity,
                "unit_price": price,
                "line": line,
                "stock": stock,
            }
        )
    return {"id": str(cart.id), "items": rows, "total": total, "count": count}


def paystack_on() -> bool:
    return bool(os.getenv("PAYSTACK_SECRET_KEY"))


def new_reference(demo: bool) -> str:
    stem = secrets.token_hex(6)
    return f"{'demo' if demo else 'lizx'}_{stem}"


async def checkout(cart: Cart, user: User | None, name: str, email: str, phone: str, note: str | None, origin: str):
    items = await CartItem.filter(cart=cart).prefetch_related("product", "service")
    if not items:
        raise ValueError("The basket is empty")
    total = 0
    lines = []
    for item in items:
        if item.product_id:
            product = item.product
            if product.stock < item.quantity:
                raise ValueError(f"Only {product.stock} of {product.name} left")
            lines.append(("product", product.id, product.name, item.quantity, product.price))
            total += product.price * item.quantity
        else:
            service = item.service
            lines.append(("service", service.id, service.name, item.quantity, service.price))
            total += service.price * item.quantity
    demo = not paystack_on()
    reference = new_reference(demo)
    order = await Order.create(
        reference=reference,
        user=user,
        customer_name=name,
        email=email,
        phone=phone,
        total=total,
        note=note,
        demo=demo,
        status=OrderStatus.PENDING,
    )
    for kind, ref, label, qty, price in lines:
        await OrderItem.create(
            order=order,
            kind=kind,
            ref_id=ref,
            name=label,
            quantity=qty,
            unit_price=price,
        )
    await CartItem.filter(cart=cart).delete()
    pay = await start_payment(order, origin)
    return order, pay


async def start_payment(order: Order, origin: str) -> dict:
    if order.demo or not paystack_on():
        order.demo = True
        await order.save()
        return {
            "reference": order.reference,
            "mode": "demo",
            "authorization_url": None,
            "message": "Paystack keys are not set. The desk will simulate this charge.",
        }
    callback = os.getenv("PAYSTACK_CALLBACK_URL") or f"{origin.rstrip('/')}/checkout?reference={order.reference}"
    payload = {
        "email": order.email,
        "amount": order.total * 100,
        "reference": order.reference,
        "currency": "NGN",
        "callback_url": callback,
        "metadata": {"order_id": str(order.id), "studio": "Liz X"},
    }
    data = await _paystack("POST", "/transaction/initialize", payload)
    access = data.get("data") or {}
    order.paystack_access = access.get("access_code")
    await order.save()
    return {
        "reference": order.reference,
        "mode": "paystack",
        "authorization_url": access.get("authorization_url"),
        "message": "Continue on Paystack.",
    }


async def _paystack(method: str, path: str, payload: dict | None = None) -> dict:
    secret = os.environ["PAYSTACK_SECRET_KEY"]

    def _call():
        body = None if payload is None else json.dumps(payload).encode()
        request = urllib.request.Request(
            f"https://api.paystack.co{path}",
            data=body,
            method=method,
            headers={
                "Authorization": f"Bearer {secret}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode()
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = {"message": raw or "Paystack refused the request"}
            raise ValueError(parsed.get("message") or "Paystack refused the request") from exc

    return await asyncio.to_thread(_call)


def webhook_ok(raw: bytes, signature: str | None) -> bool:
    secret = os.getenv("PAYSTACK_SECRET_KEY")
    if not secret or not signature:
        return False
    digest = hmac.new(secret.encode(), raw, hashlib.sha512).hexdigest()
    return hmac.compare_digest(digest, signature)


async def mark_paid(reference: str) -> Order:
    order = await Order.get_or_none(reference=reference)
    if not order:
        raise LookupError("Order not found")
    if order.status in {OrderStatus.PAID, OrderStatus.FULFILLED}:
        return order
    items = await OrderItem.filter(order=order)
    for item in items:
        if item.kind != "product" or not item.ref_id:
            continue
        product = await Product.get_or_none(id=item.ref_id)
        if not product or product.stock < item.quantity:
            order.status = OrderStatus.FAILED
            await order.save()
            raise ValueError(
                f"Not enough {item.name} left to complete this order"
            )
    for item in items:
        if item.kind != "product" or not item.ref_id:
            continue
        product = await Product.get(id=item.ref_id)
        product.stock -= item.quantity
        await product.save()
        await ProductLog.create(
            event=ProductEvent.SALE,
            product=product,
            quantity=item.quantity,
            note=f"Order {order.reference}",
            actor_id=order.user_id,
        )
    order.status = OrderStatus.PAID
    order.paid_at = datetime.now(timezone.utc)
    await order.save()
    return order


async def verify_payment(reference: str) -> Order:
    order = await Order.get_or_none(reference=reference)
    if not order:
        raise LookupError("Order not found")
    if order.status in {OrderStatus.PAID, OrderStatus.FULFILLED}:
        return order
    if order.demo or reference.startswith("demo_") or not paystack_on():
        return await mark_paid(reference)
    data = await _paystack("GET", f"/transaction/verify/{reference}", None)
    payload = data.get("data") or {}
    if payload.get("status") != "success":
        raise ValueError("Paystack has not confirmed this payment yet")
    if int(payload.get("amount") or 0) < order.total * 100:
        raise ValueError("The amount paid does not match the order")
    return await mark_paid(reference)


async def load_order(order: Order) -> dict:
    items = await OrderItem.filter(order=order)
    return order_out(order, items)


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=LAGOS)
    return value.astimezone(timezone.utc)


async def bookable_staff() -> list[User]:
    return await User.filter(bookable=True, active=True).order_by("name")


async def slots_for(day, duration: int, staff_id: UUID | None) -> list[dict]:
    hours = OPENING_HOURS.get(day.weekday())
    if not hours:
        return []
    open_h, close_h = hours
    open_at = datetime.combine(day, datetime.min.time(), tzinfo=LAGOS).replace(hour=open_h)
    close_at = datetime.combine(day, datetime.min.time(), tzinfo=LAGOS).replace(hour=close_h)
    dur = timedelta(minutes=duration)
    now = datetime.now(LAGOS)
    staff = await bookable_staff()
    if staff_id:
        staff = [person for person in staff if person.id == staff_id]
    if not staff:
        return []
    day_start = open_at.astimezone(timezone.utc)
    day_end = close_at.astimezone(timezone.utc)
    booked = await Appointment.filter(
        status__in=BUSY,
        starts_at__lt=day_end,
        starts_at__gte=day_start - timedelta(hours=8),
    )
    cursor = open_at
    found = []
    while cursor + dur <= close_at:
        if cursor >= now + timedelta(minutes=30):
            free = []
            for person in staff:
                clash = False
                for appt in booked:
                    if appt.staff_id and appt.staff_id != person.id:
                        continue
                    if appt.staff_id is None and staff_id is not None:
                        continue
                    start = appt.starts_at.astimezone(LAGOS)
                    end = start + timedelta(minutes=appt.duration_minutes)
                    if cursor < end and cursor + dur > start and (
                        appt.staff_id == person.id or appt.staff_id is None
                    ):
                        clash = True
                        break
                if not clash:
                    free.append(person)
            if free:
                chosen = min(free, key=lambda person: person.name)
                found.append(
                    {
                        "starts_at": cursor.isoformat(),
                        "staff_id": str(chosen.id),
                        "staff_name": chosen.name,
                    }
                )
        cursor += timedelta(minutes=30)
    return found


async def create_booking(body, user: User | None) -> Appointment:
    service = await Service.get_or_none(id=body.service_id, active=True)
    if not service:
        raise LookupError("That service is not on the menu")
    starts = _aware(body.starts_at).astimezone(LAGOS)
    if starts < datetime.now(LAGOS) + timedelta(minutes=20):
        raise ValueError("Pick a later chair")
    available = await slots_for(starts.date(), service.duration_minutes, body.staff_id)
    match = next(
        (
            slot
            for slot in available
            if abs(
                datetime.fromisoformat(slot["starts_at"]) - starts
            ).total_seconds()
            < 60
        ),
        None,
    )
    if not match:
        raise ValueError("That chair is not free")
    staff = await User.get(id=UUID(match["staff_id"]))
    return await Appointment.create(
        user=user,
        service=service,
        staff=staff,
        customer_name=body.name.strip(),
        email=body.email,
        phone=body.phone.strip(),
        starts_at=starts.astimezone(timezone.utc),
        duration_minutes=service.duration_minutes,
        status=AppointmentStatus.REQUESTED,
        notes=(body.notes or "").strip() or None,
        calendar_token=secrets.token_urlsafe(24),
    )


def ics_body(appointment: Appointment, service: Service) -> str:
    start = appointment.starts_at.astimezone(timezone.utc)
    end = start + timedelta(minutes=appointment.duration_minutes)
    fmt = "%Y%m%dT%H%M%SZ"

    def esc(value: str) -> str:
        return (
            value.replace("\\", "\\\\")
            .replace(";", "\\;")
            .replace(",", "\\,")
            .replace("\n", "\\n")
        )

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Liz X//Studio//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{appointment.id}@lizx",
        f"DTSTAMP:{datetime.now(timezone.utc).strftime(fmt)}",
        f"DTSTART:{start.strftime(fmt)}",
        f"DTEND:{end.strftime(fmt)}",
        f"SUMMARY:{esc('Liz X — ' + service.name)}",
        f"LOCATION:{esc(service.location or STUDIO['address'])}",
        f"DESCRIPTION:{esc(appointment.notes or 'Chair at Liz X.')}",
        "END:VEVENT",
        "END:VCALENDAR",
        "",
    ]
    return "\r\n".join(lines)


async def visible_orders(user: User):
    from liz_x.auth import is_staff

    if is_staff(user):
        return await Order.all().order_by("-created_at").limit(100)
    return await Order.filter(Q(user=user) | Q(email=user.email)).order_by("-created_at").limit(50)


async def public_products(query: str, category: str | None, page: int, limit: int, include_hidden: bool):
    filters = Product.all()
    if not include_hidden:
        filters = filters.filter(active=True)
    if category:
        filters = filters.filter(category__iexact=category)
    if query:
        filters = filters.filter(Q(name__icontains=query) | Q(description__icontains=query) | Q(category__icontains=query))
    total = await filters.count()
    rows = await filters.order_by("category", "name").offset((page - 1) * limit).limit(limit)
    return [product_out(row) for row in rows], total


async def public_services(query: str, category: str | None, include_hidden: bool):
    filters = Service.all()
    if not include_hidden:
        filters = filters.filter(active=True)
    if category:
        filters = filters.filter(category__iexact=category)
    if query:
        filters = filters.filter(Q(name__icontains=query) | Q(description__icontains=query))
    rows = await filters.order_by("category", "price")
    return [service_out(row) for row in rows]


def staff_role(user: User) -> bool:
    role = user.role.value if isinstance(user.role, Role) else str(user.role)
    return role in {Role.EMPLOYEE.value, Role.MANAGER.value, Role.SUPERADMIN.value}
