"""HTTP surface for the floor, the basket, the chairs, and the desk."""

from uuid import UUID

from sanic import Blueprint
from sanic.response import text
from tortoise.expressions import Q

from liz_x.auth import (
    hash_password,
    is_manager,
    is_staff,
    is_super,
    load_user,
    make_token,
    role_value,
    verify_password,
)
from liz_x.http import clean_email, clear_auth_cookie, err, ok, parse, set_auth_cookie
from liz_x.models import (
    Appointment,
    AppointmentStatus,
    Order,
    OrderStatus,
    Product,
    ProductEvent,
    ProductLog,
    Reminder,
    Role,
    Service,
    User,
)
from liz_x.ops import (
    add_to_cart,
    bookable_staff,
    checkout,
    create_booking,
    dump_cart,
    ensure_cart,
    ics_body,
    load_order,
    mark_paid,
    public_products,
    public_services,
    slots_for,
    start_payment,
    unique_slug,
    verify_payment,
    webhook_ok,
)
from liz_x.scheduler import dispatch_reminders
from liz_x.serializers import appointment_out, product_out, service_out, user_out
from liz_x.studio import STUDIO
from liz_x.utils.tortoise_conf import using_postgres
from liz_x.validators import (
    BookIn,
    CartAdd,
    CartQty,
    CheckoutIn,
    LoginIn,
    ProductIn,
    ProductPatch,
    RegisterIn,
    RolePatch,
    ServiceIn,
    ServicePatch,
    StatusIn,
    VerifyIn,
)

bp = Blueprint("api")

APPT_STATUS = {item.value for item in AppointmentStatus}
ORDER_STATUS = {item.value for item in OrderStatus}


def _origin(request) -> str:
    return request.headers.get("origin") or "http://127.0.0.1:8080"


async def _product_by_key(key: str) -> Product | None:
    try:
        return await Product.get_or_none(id=UUID(key))
    except ValueError:
        return await Product.get_or_none(slug=key)


async def _service_by_key(key: str) -> Service | None:
    try:
        return await Service.get_or_none(id=UUID(key))
    except ValueError:
        return await Service.get_or_none(slug=key)


@bp.get("/health")
async def health(_request):
    return ok({"ok": True, "postgres": using_postgres(), "studio": STUDIO["name"]})


@bp.get("/studio")
async def studio(_request):
    return ok(STUDIO)


@bp.post("/auth/register")
async def register(request):
    body, error = parse(RegisterIn, request)
    if error:
        return error
    email = clean_email(body.email)
    if not email:
        return err("Enter a real email", 400)
    if await User.filter(email=email).exists():
        return err("That email already has a chair card", 409)
    user = await User.create(
        email=email,
        name=body.name.strip(),
        phone=(body.phone or "").strip() or None,
        password_hash=hash_password(body.password),
        role=Role.CUSTOMER,
    )
    await ensure_cart(request, user)
    token = make_token(user)
    response = ok({"user": user_out(user), "token": token}, status=201)
    set_auth_cookie(response, token)
    return response


@bp.post("/auth/login")
async def login(request):
    body, error = parse(LoginIn, request)
    if error:
        return error
    email = clean_email(body.email)
    user = await User.get_or_none(email=email) if email else None
    if not user or not user.active or not verify_password(body.password, user.password_hash):
        return err("Email or password is wrong", 401)
    await ensure_cart(request, user)
    token = make_token(user)
    response = ok({"user": user_out(user), "token": token})
    set_auth_cookie(response, token)
    return response


@bp.post("/auth/logout")
async def logout(_request):
    response = ok({"bye": True})
    clear_auth_cookie(response)
    return response


@bp.get("/auth/me")
async def me(request):
    user = await load_user(request)
    return ok(user_out(user) if user else None)


@bp.get("/products")
async def list_products(request):
    user = await load_user(request)
    page = max(int(request.args.get("page", 1) or 1), 1)
    limit = min(max(int(request.args.get("limit", 24) or 24), 1), 100)
    query = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip() or None
    include_hidden = request.args.get("all") == "1" and is_manager(user)
    rows, total = await public_products(query, category, page, limit, include_hidden)
    nxt = page + 1 if page * limit < total else None
    return ok(rows, page=page, limit=limit, total=total, nextPage=nxt)


@bp.get("/products/<key>")
async def get_product(request, key: str):
    user = await load_user(request)
    product = await _product_by_key(key)
    if not product or (not product.active and not is_manager(user)):
        return err("Not on the floor", 404)
    return ok(product_out(product))


@bp.post("/products")
async def create_product(request):
    user = await load_user(request)
    if not is_manager(user):
        return err("Managers stock the floor", 403)
    body, error = parse(ProductIn, request)
    if error:
        return error
    product = await Product.create(
        name=body.name.strip(),
        slug=await unique_slug(Product, body.name),
        category=body.category.strip(),
        price=body.price,
        stock=body.stock,
        description=body.description.strip(),
        location=(body.location or STUDIO["address"]).strip(),
    )
    await ProductLog.create(
        event=ProductEvent.ADD,
        product=product,
        quantity=body.stock,
        note="Added from the desk",
        actor=user,
    )
    return ok(product_out(product), status=201)


@bp.patch("/products/<key>")
async def patch_product(request, key: str):
    user = await load_user(request)
    if not is_manager(user):
        return err("Managers stock the floor", 403)
    product = await _product_by_key(key)
    if not product:
        return err("Not on the floor", 404)
    body, error = parse(ProductPatch, request)
    if error:
        return error
    data = body.model_dump(exclude_unset=True)
    if "name" in data and data["name"] != product.name:
        data["slug"] = await unique_slug(Product, data["name"])
        data["name"] = data["name"].strip()
    await product.update_from_dict(data)
    await product.save()
    await ProductLog.create(
        event=ProductEvent.UPDATE,
        product=product,
        quantity=data.get("stock"),
        note="Desk update",
        actor=user,
    )
    return ok(product_out(product))


@bp.delete("/products/<key>")
async def delete_product(request, key: str):
    user = await load_user(request)
    if not is_manager(user):
        return err("Managers stock the floor", 403)
    product = await _product_by_key(key)
    if not product:
        return err("Not on the floor", 404)
    await ProductLog.create(
        event=ProductEvent.DELETE,
        product=product,
        note="Retired from the floor",
        actor=user,
    )
    product.active = False
    await product.save()
    return ok({"retired": True})


@bp.get("/services")
async def list_services(request):
    user = await load_user(request)
    query = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip() or None
    include_hidden = request.args.get("all") == "1" and is_manager(user)
    return ok(await public_services(query, category, include_hidden))


@bp.get("/services/<key>")
async def get_service(request, key: str):
    user = await load_user(request)
    service = await _service_by_key(key)
    if not service or (not service.active and not is_manager(user)):
        return err("Not on the menu", 404)
    return ok(service_out(service))


@bp.post("/services")
async def create_service(request):
    user = await load_user(request)
    if not is_manager(user):
        return err("Managers write the menu", 403)
    body, error = parse(ServiceIn, request)
    if error:
        return error
    service = await Service.create(
        name=body.name.strip(),
        slug=await unique_slug(Service, body.name),
        category=body.category.strip(),
        price=body.price,
        duration_minutes=body.duration_minutes,
        description=body.description.strip(),
        location=(body.location or STUDIO["address"]).strip(),
    )
    return ok(service_out(service), status=201)


@bp.patch("/services/<key>")
async def patch_service(request, key: str):
    user = await load_user(request)
    if not is_manager(user):
        return err("Managers write the menu", 403)
    service = await _service_by_key(key)
    if not service:
        return err("Not on the menu", 404)
    body, error = parse(ServicePatch, request)
    if error:
        return error
    data = body.model_dump(exclude_unset=True)
    if "name" in data and data["name"] != service.name:
        data["slug"] = await unique_slug(Service, data["name"])
    await service.update_from_dict(data)
    await service.save()
    return ok(service_out(service))


@bp.get("/cart")
async def get_cart(request):
    user = await load_user(request)
    cart = await ensure_cart(request, user)
    return ok(await dump_cart(cart))


@bp.post("/cart/items")
async def post_cart_item(request):
    user = await load_user(request)
    body, error = parse(CartAdd, request)
    if error:
        return error
    cart = await ensure_cart(request, user)
    try:
        await add_to_cart(cart, body.product_id, body.service_id, body.quantity)
    except LookupError as exc:
        return err(str(exc), 404)
    except ValueError as exc:
        return err(str(exc), 400)
    return ok(await dump_cart(cart))


@bp.patch("/cart/items/<item_id>")
async def patch_cart_item(request, item_id: str):
    user = await load_user(request)
    body, error = parse(CartQty, request)
    if error:
        return error
    cart = await ensure_cart(request, user)
    from liz_x.models import CartItem

    try:
        item = await CartItem.get_or_none(id=UUID(item_id), cart=cart)
    except ValueError:
        item = None
    if not item:
        return err("Not in the basket", 404)
    if body.quantity == 0:
        await item.delete()
    else:
        item.quantity = body.quantity
        await item.save()
    return ok(await dump_cart(cart))


@bp.delete("/cart/items/<item_id>")
async def delete_cart_item(request, item_id: str):
    user = await load_user(request)
    cart = await ensure_cart(request, user)
    from liz_x.models import CartItem

    try:
        item = await CartItem.get_or_none(id=UUID(item_id), cart=cart)
    except ValueError:
        item = None
    if item:
        await item.delete()
    return ok(await dump_cart(cart))


@bp.post("/checkout")
async def post_checkout(request):
    user = await load_user(request)
    body, error = parse(CheckoutIn, request)
    if error:
        return error
    email = clean_email(body.email)
    if not email:
        return err("Enter a real email", 400)
    cart = await ensure_cart(request, user)
    try:
        order, pay = await checkout(
            cart, user, body.name.strip(), email, body.phone.strip(), body.note, _origin(request)
        )
    except ValueError as exc:
        return err(str(exc), 400)
    return ok({"order": await load_order(order), "payment": pay}, status=201)


@bp.post("/payments/verify")
async def post_verify(request):
    body, error = parse(VerifyIn, request)
    if error:
        return error
    try:
        order = await verify_payment(body.reference.strip())
    except LookupError as exc:
        return err(str(exc), 404)
    except ValueError as exc:
        return err(str(exc), 400)
    return ok(await load_order(order))


@bp.post("/payments/webhook")
async def post_webhook(request):
    signature = request.headers.get("x-paystack-signature")
    if not webhook_ok(request.body or b"", signature):
        return err("Bad signature", 400)
    event = request.json or {}
    if event.get("event") == "charge.success":
        reference = ((event.get("data") or {}).get("reference")) or ""
        if reference:
            try:
                await mark_paid(reference)
            except ValueError:
                pass
    return ok({"received": True})


@bp.get("/orders")
async def list_orders(request):
    user = await load_user(request)
    if not user:
        return err("Sign in to see orders", 401)
    from liz_x.ops import visible_orders

    orders = await visible_orders(user)
    payload = []
    for order in orders:
        payload.append(await load_order(order))
    return ok(payload)


@bp.get("/orders/<reference>")
async def get_order(request, reference: str):
    user = await load_user(request)
    order = await Order.get_or_none(reference=reference)
    if not order:
        return err("Order not found", 404)
    if user and (is_staff(user) or order.user_id == user.id or order.email == user.email):
        return ok(await load_order(order))
    # The reference is the secret for a guest who just paid.
    return ok(await load_order(order))


@bp.patch("/orders/<reference>")
async def patch_order(request, reference: str):
    user = await load_user(request)
    if not is_staff(user):
        return err("The desk updates orders", 403)
    body, error = parse(StatusIn, request)
    if error:
        return error
    if body.status not in ORDER_STATUS:
        return err("Unknown status", 400)
    order = await Order.get_or_none(reference=reference)
    if not order:
        return err("Order not found", 404)
    if body.status == OrderStatus.PAID.value and order.status == OrderStatus.PENDING:
        try:
            order = await mark_paid(order.reference)
        except ValueError as exc:
            return err(str(exc), 400)
    else:
        order.status = OrderStatus(body.status)
        await order.save()
    return ok(await load_order(order))


@bp.post("/orders/<reference>/pay")
async def repay(request, reference: str):
    user = await load_user(request)
    order = await Order.get_or_none(reference=reference)
    if not order:
        return err("Order not found", 404)
    if user and not is_staff(user) and order.user_id not in {None, user.id} and order.email != user.email:
        return err("Not your order", 403)
    if order.status != OrderStatus.PENDING:
        return err("This order is no longer waiting on payment", 400)
    pay = await start_payment(order, _origin(request))
    return ok({"order": await load_order(order), "payment": pay})


@bp.get("/staff")
async def list_staff(_request):
    people = await bookable_staff()
    return ok(
        [
            {"id": str(person.id), "name": person.name, "title": person.title}
            for person in people
        ]
    )


@bp.get("/availability")
async def availability(request):
    service_key = request.args.get("service") or ""
    day = request.args.get("date") or ""
    staff_key = request.args.get("staff") or ""
    service = await _service_by_key(service_key)
    if not service:
        return err("Choose a service", 400)
    try:
        from datetime import date

        booked_day = date.fromisoformat(day)
    except ValueError:
        return err("Use a YYYY-MM-DD date", 400)
    staff_id = None
    if staff_key:
        try:
            staff_id = UUID(staff_key)
        except ValueError:
            return err("Unknown stylist", 400)
    return ok(await slots_for(booked_day, service.duration_minutes, staff_id))


@bp.post("/appointments")
async def post_appointment(request):
    user = await load_user(request)
    body, error = parse(BookIn, request)
    if error:
        return error
    email = clean_email(body.email)
    if not email:
        return err("Enter a real email", 400)
    body.email = email
    try:
        appointment = await create_booking(body, user)
    except LookupError as exc:
        return err(str(exc), 404)
    except ValueError as exc:
        return err(str(exc), 400)
    await appointment.fetch_related("service", "staff")
    return ok(appointment_out(appointment, privileged=True), status=201)


@bp.get("/appointments")
async def list_appointments(request):
    user = await load_user(request)
    if not user:
        return err("Sign in to see chairs", 401)
    if is_staff(user):
        rows = await Appointment.all().order_by("starts_at").prefetch_related("service", "staff").limit(100)
        privileged = True
    else:
        rows = (
            await Appointment.filter(Q(user=user) | Q(email=user.email))
            .order_by("starts_at")
            .prefetch_related("service", "staff")
        )
        privileged = True
    return ok([appointment_out(row, privileged=privileged) for row in rows])


@bp.patch("/appointments/<aid>")
async def patch_appointment(request, aid: str):
    user = await load_user(request)
    if not user:
        return err("Sign in required", 401)
    body, error = parse(StatusIn, request)
    if error:
        return error
    if body.status not in APPT_STATUS:
        return err("Unknown status", 400)
    try:
        appointment = await Appointment.get_or_none(id=UUID(aid))
    except ValueError:
        appointment = None
    if not appointment:
        return err("Chair not found", 404)
    await appointment.fetch_related("service", "staff")
    owns = appointment.user_id == user.id or appointment.email == user.email
    if is_staff(user):
        appointment.status = AppointmentStatus(body.status)
    elif owns and body.status == AppointmentStatus.CANCELLED.value and appointment.status in {
        AppointmentStatus.REQUESTED,
        AppointmentStatus.CONFIRMED,
    }:
        appointment.status = AppointmentStatus.CANCELLED
    else:
        return err("You cannot change this chair", 403)
    await appointment.save()
    return ok(appointment_out(appointment, privileged=True))


@bp.get("/appointments/<aid>/calendar")
async def calendar(request, aid: str):
    token = request.args.get("token") or ""
    try:
        appointment = await Appointment.get_or_none(id=UUID(aid))
    except ValueError:
        appointment = None
    if not appointment or not token or token != appointment.calendar_token:
        return err("Calendar link is not valid", 404)
    await appointment.fetch_related("service")
    body = ics_body(appointment, appointment.service)
    return text(
        body,
        content_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="liz-x.ics"'},
    )


@bp.get("/reminders")
async def reminders(request):
    user = await load_user(request)
    if not user:
        return err("Sign in to see reminders", 401)
    if is_staff(user):
        rows = await Reminder.all().order_by("-sent_at").prefetch_related("appointment__service").limit(40)
    else:
        rows = (
            await Reminder.filter(Q(appointment__user=user) | Q(appointment__email=user.email))
            .order_by("-sent_at")
            .prefetch_related("appointment__service")
            .limit(40)
        )
    return ok(
        [
            {
                "id": str(row.id),
                "kind": row.kind,
                "message": row.message,
                "sent_at": row.sent_at.isoformat() if row.sent_at else None,
                "appointment_id": str(row.appointment_id),
                "service": row.appointment.service.name if row.appointment.service else None,
            }
            for row in rows
        ]
    )


@bp.get("/admin/overview")
async def overview(request):
    user = await load_user(request)
    if not is_staff(user):
        return err("Desk only", 403)
    from datetime import datetime, timedelta, timezone

    start = datetime.now(timezone.utc) - timedelta(days=1)
    paid = await Order.filter(status__in=[OrderStatus.PAID, OrderStatus.FULFILLED])
    revenue = sum(order.total for order in paid)
    upcoming = await Appointment.filter(
        status__in=[AppointmentStatus.REQUESTED, AppointmentStatus.CONFIRMED],
        starts_at__gte=datetime.now(timezone.utc),
    ).count()
    low = await Product.filter(active=True, stock__lte=3).count()
    recent = await Order.filter(created_at__gte=start).count()
    return ok(
        {
            "revenue_paid": revenue,
            "orders_paid": len(paid),
            "orders_recent": recent,
            "upcoming_chairs": upcoming,
            "low_stock": low,
            "role": role_value(user),
        }
    )


@bp.get("/admin/users")
async def admin_users(request):
    user = await load_user(request)
    if not is_manager(user):
        return err("Managers see the book", 403)
    people = await User.all().order_by("role", "name")
    return ok([user_out(person) for person in people])


@bp.patch("/admin/users/<uid>")
async def patch_user(request, uid: str):
    actor = await load_user(request)
    if not is_super(actor):
        return err("Only the founder changes roles", 403)
    body, error = parse(RolePatch, request)
    if error:
        return error
    try:
        person = await User.get_or_none(id=UUID(uid))
    except ValueError:
        person = None
    if not person:
        return err("No such person", 404)
    if body.role is not None:
        if person.id == actor.id and body.role != Role.SUPERADMIN:
            others = await User.filter(role=Role.SUPERADMIN, active=True).exclude(id=actor.id).count()
            if others < 1:
                return err("The house needs one founder", 400)
        person.role = body.role
    if body.bookable is not None:
        person.bookable = body.bookable
    if body.active is not None:
        if person.id == actor.id and body.active is False:
            return err("You cannot lock yourself out", 400)
        person.active = body.active
    await person.save()
    return ok(user_out(person))


@bp.post("/admin/reminders/run")
async def run_reminders(request):
    user = await load_user(request)
    if not is_staff(user):
        return err("Desk only", 403)
    sent = await dispatch_reminders()
    return ok({"sent": sent})
