import { useMutation, useQuery } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"
import { useEffect, useState } from "react"

import { Notice, Quiet } from "../components/chrome"
import { api } from "../lib/api"
import { dayLabel, isoDate, minutes, naira, when, clock } from "../lib/format"
import type { Appointment, Service, Slot, Staff, User } from "../lib/types"

interface BookSearch {
  service: string
}

export const Route = createFileRoute("/book")({
  validateSearch: (search: Record<string, unknown>): BookSearch => ({
    service: typeof search.service === "string" ? search.service : "",
  }),
  component: Book,
})

function Book() {
  const initial = Route.useSearch()
  const me = useQuery({ queryKey: ["me"], queryFn: () => api<User | null>("/api/auth/me") })
  const services = useQuery({ queryKey: ["services"], queryFn: () => api<Service[]>("/api/services") })
  const staff = useQuery({ queryKey: ["staff"], queryFn: () => api<Staff[]>("/api/staff") })
  const menu = services.data?.data ?? []
  const [serviceId, setServiceId] = useState("")
  const [day, setDay] = useState(isoDate(1))
  const [slot, setSlot] = useState<Slot | null>(null)
  const [name, setName] = useState("")
  const [email, setEmail] = useState("")
  const [phone, setPhone] = useState("")
  const [notes, setNotes] = useState("")
  const [booked, setBooked] = useState<Appointment | null>(null)
  const [error, setError] = useState("")

  useEffect(() => {
    if (!menu.length || serviceId) return
    const match = menu.find((item) => item.slug === initial.service)
    setServiceId((match ?? menu[0]).id)
  }, [menu, initial.service, serviceId])

  useEffect(() => {
    const person = me.data?.data
    if (!person) return
    setName((value) => value || person.name)
    setEmail((value) => value || person.email)
    setPhone((value) => value || person.phone || "")
  }, [me.data])

  const chosen = menu.find((item) => item.id === serviceId)
  const slots = useQuery({
    queryKey: ["slots", serviceId, day],
    enabled: Boolean(serviceId && day),
    queryFn: () =>
      api<Slot[]>(`/api/availability?service=${serviceId}&date=${day}`),
  })

  const book = useMutation({
    mutationFn: () =>
      api<Appointment>("/api/appointments", {
        method: "POST",
        body: JSON.stringify({
          service_id: serviceId,
          staff_id: slot?.staff_id,
          starts_at: slot?.starts_at,
          name,
          email,
          phone,
          notes,
        }),
      }),
    onSuccess: (result) => {
      setBooked(result.data)
      setError("")
    },
    onError: (err: Error) => setError(err.message),
  })

  if (booked) {
    return (
      <div className="max-w-xl">
        <p className="text-xs tracking-widest text-copper uppercase">Chair held</p>
        <h1 className="mt-2 font-display text-5xl leading-none">{booked.service?.name}</h1>
        <p className="mt-4 text-lg">{when(booked.starts_at)}</p>
        <p className="text-muted">With {booked.staff?.name}. Status: {booked.status}.</p>
        <p className="mt-2 text-sm text-muted">
          A reminder lands on your account about a day before, and again when the chair is close.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          {booked.google_url ? (
            <a className="btn btn-copper" href={booked.google_url} target="_blank" rel="noreferrer">
              Add to Google Calendar
            </a>
          ) : null}
          {booked.ics_path ? (
            <a className="btn btn-line" href={booked.ics_path}>
              Download calendar file
            </a>
          ) : null}
        </div>
      </div>
    )
  }

  return (
    <div className="grid gap-8 md:grid-cols-12">
      <div className="md:col-span-5">
        <p className="text-xs tracking-widest text-copper uppercase">Book</p>
        <h1 className="mt-2 font-display text-5xl leading-none">Take a chair.</h1>
        <p className="mt-4 text-muted">
          Monday is closed. Sunday is a short day. Pick a service, then a time that is actually free.
        </p>
        {chosen ? (
          <p className="mt-6 font-display text-3xl">
            {chosen.name}
            <span className="mt-1 block text-base text-muted">
              {minutes(chosen.duration_minutes)} · {naira(chosen.price)}
            </span>
          </p>
        ) : null}
      </div>
      <form
        className="grid gap-4 md:col-span-7"
        onSubmit={(event) => {
          event.preventDefault()
          if (!slot) {
            setError("Pick a time")
            return
          }
          book.mutate()
        }}
      >
        <label className="grid gap-1 text-sm">
          Service
          <select className="field" value={serviceId} onChange={(event) => { setServiceId(event.target.value); setSlot(null) }}>
            {menu.map((service) => (
              <option key={service.id} value={service.id}>
                {service.name}
              </option>
            ))}
          </select>
        </label>
        <div className="flex gap-2 overflow-x-auto pb-1">
          {Array.from({ length: 10 }, (_, index) => isoDate(index)).map((date) => (
            <button
              key={date}
              type="button"
              className={date === day ? "btn btn-ink" : "btn btn-line"}
              onClick={() => { setDay(date); setSlot(null) }}
            >
              {dayLabel(date)}
            </button>
          ))}
        </div>
        {slots.isLoading ? <Quiet>Checking the book…</Quiet> : null}
        {slots.isError ? <Notice>Could not read the book.</Notice> : null}
        <div className="flex flex-wrap gap-2">
          {(slots.data?.data ?? []).map((item) => {
            const active = slot?.starts_at === item.starts_at && slot.staff_id === item.staff_id
            return (
              <button
                key={`${item.starts_at}-${item.staff_id}`}
                type="button"
                className={active ? "btn btn-copper" : "btn btn-line"}
                onClick={() => setSlot(item)}
              >
                {clock(item.starts_at)} · {item.staff_name.split(" ")[0]}
              </button>
            )
          })}
        </div>
        {slots.data && slots.data.data.length === 0 ? (
          <Quiet>No chairs that day. Monday is closed, and Sunday ends at 4.</Quiet>
        ) : null}
        <div className="grid gap-3 md:grid-cols-2">
          <input className="field" placeholder="Your name" value={name} onChange={(event) => setName(event.target.value)} required />
          <input className="field" type="email" placeholder="Email" value={email} onChange={(event) => setEmail(event.target.value)} required />
          <input className="field md:col-span-2" placeholder="Phone" value={phone} onChange={(event) => setPhone(event.target.value)} required />
          <textarea className="field md:col-span-2" placeholder="Notes for the stylist" value={notes} onChange={(event) => setNotes(event.target.value)} />
        </div>
        <p className="text-xs text-muted">
          Stylists on the floor: {(staff.data?.data ?? []).map((person) => person.name).join(", ") || "…"}.
          The first free chair is offered with the time.
        </p>
        {error ? <Notice>{error}</Notice> : null}
        <button className="btn btn-ink" type="submit" disabled={book.isPending}>
          Hold this chair
        </button>
      </form>
    </div>
  )
}
