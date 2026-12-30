"""In-process reminders. One scheduler, one Sanic process."""

from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from liz_x.models import Appointment, AppointmentStatus, Reminder
from liz_x.studio import STUDIO

_scheduler: AsyncIOScheduler | None = None
OPEN = (AppointmentStatus.REQUESTED, AppointmentStatus.CONFIRMED)


def _when(appointment: Appointment) -> str:
    from zoneinfo import ZoneInfo

    local = appointment.starts_at.astimezone(ZoneInfo("Africa/Lagos"))
    hour = local.strftime("%I").lstrip("0") or "12"
    return f"{local.strftime('%A')} {local.day} {local.strftime('%b')}, {hour}:{local.strftime('%M %p')}"


async def dispatch_reminders() -> int:
    now = datetime.now(timezone.utc)
    horizon = now + timedelta(hours=24)
    rows = await Appointment.filter(
        status__in=OPEN,
        starts_at__gt=now,
        starts_at__lte=horizon,
    ).prefetch_related("service")
    sent = 0
    for appointment in rows:
        hours = (appointment.starts_at - now).total_seconds() / 3600
        service = appointment.service.name if appointment.service else "your chair"
        when = _when(appointment)
        if hours <= 24 and not appointment.reminder_24h_sent and hours > 2:
            await Reminder.create(
                appointment=appointment,
                kind="24h",
                message=(
                    f"Tomorrow-ish: {service} is {when} at {STUDIO['address']}. "
                    "Move it from your account if the day changed."
                ),
            )
            appointment.reminder_24h_sent = True
            sent += 1
        if hours <= 2 and not appointment.reminder_2h_sent:
            await Reminder.create(
                appointment=appointment,
                kind="2h",
                message=(
                    f"Soon: {service} is {when}. {STUDIO['address']}. "
                    "Come with clean hair if this is an install."
                ),
            )
            appointment.reminder_2h_sent = True
            sent += 1
        if appointment.reminder_24h_sent or appointment.reminder_2h_sent:
            await appointment.save()
    return sent


def start_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        return
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(
        dispatch_reminders,
        "interval",
        minutes=1,
        id="lizx-reminders",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    _scheduler = scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is None:
        return
    _scheduler.shutdown(wait=False)
    _scheduler = None
