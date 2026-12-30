from urllib.parse import urlencode

from liz_x.http import enum_value
from liz_x.models import Appointment, Order, Product, Service, User
from liz_x.studio import STUDIO


def user_out(user: User) -> dict:
    return {
        "id": str(user.id),
        "email": user.email,
        "name": user.name,
        "phone": user.phone,
        "title": user.title,
        "role": enum_value(user.role),
        "bookable": user.bookable,
        "active": user.active,
    }


def product_out(product: Product) -> dict:
    return {
        "id": str(product.id),
        "name": product.name,
        "slug": product.slug,
        "description": product.description,
        "category": product.category,
        "price": product.price,
        "stock": product.stock,
        "location": product.location,
        "active": product.active,
        "created_at": product.created_at.isoformat() if product.created_at else None,
        "updated_at": product.updated_at.isoformat() if product.updated_at else None,
    }


def service_out(service: Service) -> dict:
    return {
        "id": str(service.id),
        "name": service.name,
        "slug": service.slug,
        "description": service.description,
        "category": service.category,
        "price": service.price,
        "duration_minutes": service.duration_minutes,
        "location": service.location or STUDIO["address"],
        "active": service.active,
    }


def google_calendar_url(appointment: Appointment, service: Service) -> str:
    start = appointment.starts_at
    from datetime import timedelta, timezone

    end = start + timedelta(minutes=appointment.duration_minutes)
    fmt = "%Y%m%dT%H%M%SZ"
    params = urlencode(
        {
            "action": "TEMPLATE",
            "text": f"Liz X — {service.name}",
            "dates": f"{start.astimezone(timezone.utc).strftime(fmt)}/{end.astimezone(timezone.utc).strftime(fmt)}",
            "details": appointment.notes or "Chair booked at Liz X.",
            "location": service.location or STUDIO["address"],
        }
    )
    return f"https://calendar.google.com/calendar/render?{params}"


def appointment_out(appointment: Appointment, *, privileged: bool) -> dict:
    service = appointment.service
    staff = appointment.staff
    payload = {
        "id": str(appointment.id),
        "service": service_out(service) if service else None,
        "staff": user_out(staff) if staff else None,
        "customer_name": appointment.customer_name,
        "email": appointment.email,
        "phone": appointment.phone,
        "starts_at": appointment.starts_at.isoformat(),
        "duration_minutes": appointment.duration_minutes,
        "status": enum_value(appointment.status),
        "notes": appointment.notes,
    }
    if privileged and service:
        payload["calendar_token"] = appointment.calendar_token
        payload["google_url"] = google_calendar_url(appointment, service)
        payload["ics_path"] = (
            f"/api/appointments/{appointment.id}/calendar?token={appointment.calendar_token}"
        )
    return payload


def order_out(order: Order, items: list) -> dict:
    return {
        "id": str(order.id),
        "reference": order.reference,
        "customer_name": order.customer_name,
        "email": order.email,
        "phone": order.phone,
        "status": enum_value(order.status),
        "total": order.total,
        "note": order.note,
        "demo": order.demo,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "paid_at": order.paid_at.isoformat() if order.paid_at else None,
        "items": [
            {
                "id": str(item.id),
                "kind": item.kind,
                "name": item.name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
            }
            for item in items
        ],
    }
