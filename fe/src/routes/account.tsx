import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { Link, createFileRoute } from "@tanstack/react-router"

import { Quiet } from "../components/chrome"
import { api, setToken } from "../lib/api"
import { naira, when } from "../lib/format"
import type { Appointment, Order, Reminder, User } from "../lib/types"

export const Route = createFileRoute("/account")({
  component: Account,
})

function Account() {
  const client = useQueryClient()
  const me = useQuery({ queryKey: ["me"], queryFn: () => api<User | null>("/api/auth/me") })
  const person = me.data?.data
  const orders = useQuery({
    queryKey: ["orders"],
    enabled: Boolean(person),
    queryFn: () => api<Order[]>("/api/orders"),
  })
  const chairs = useQuery({
    queryKey: ["appointments"],
    enabled: Boolean(person),
    queryFn: () => api<Appointment[]>("/api/appointments"),
  })
  const reminders = useQuery({
    queryKey: ["reminders"],
    enabled: Boolean(person),
    queryFn: () => api<Reminder[]>("/api/reminders"),
  })
  const cancel = useMutation({
    mutationFn: (id: string) =>
      api<Appointment>(`/api/appointments/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: "cancelled" }),
      }),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ["appointments"] })
    },
  })

  if (me.isLoading) return <Quiet>Checking your card…</Quiet>
  if (!person) {
    return (
      <div>
        <h1 className="font-display text-5xl leading-none">Your account lives behind a card.</h1>
        <Link to="/login" className="btn btn-copper mt-6">
          Sign in
        </Link>
      </div>
    )
  }

  return (
    <div className="grid gap-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs tracking-widest text-copper uppercase">{person.role}</p>
          <h1 className="mt-2 font-display text-5xl leading-none">{person.name}</h1>
          <p className="mt-2 text-muted">{person.email}</p>
        </div>
        <button
          type="button"
          className="btn btn-line"
          onClick={async () => {
            await api("/api/auth/logout", { method: "POST" })
            setToken(null)
            await client.invalidateQueries({ queryKey: ["me"] })
          }}
        >
          Sign out
        </button>
      </div>

      <section>
        <h2 className="font-display text-3xl">Reminders</h2>
        <ul className="mt-3 grid gap-2">
          {(reminders.data?.data ?? []).map((item) => (
            <li key={item.id} className="panel p-4">
              <span className="text-xs tracking-widest text-copper uppercase">{item.kind}</span>
              <p className="mt-1">{item.message}</p>
            </li>
          ))}
        </ul>
        {reminders.data && reminders.data.data.length === 0 ? (
          <Quiet>Nothing waiting. A chair inside the next day will leave a note here.</Quiet>
        ) : null}
      </section>

      <section>
        <h2 className="font-display text-3xl">Chairs</h2>
        <ul className="mt-3 grid gap-3">
          {(chairs.data?.data ?? []).map((item) => (
            <li key={item.id} className="panel p-4">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <span className="font-display text-2xl">{item.service?.name}</span>
                <span className="text-xs tracking-widest text-muted uppercase">{item.status}</span>
              </div>
              <p className="text-sm text-muted">{when(item.starts_at)} · {item.staff?.name}</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {item.google_url ? (
                  <a className="btn btn-line" href={item.google_url} target="_blank" rel="noreferrer">
                    Google Calendar
                  </a>
                ) : null}
                {item.ics_path ? (
                  <a className="btn btn-line" href={item.ics_path}>
                    Calendar file
                  </a>
                ) : null}
                {item.status === "requested" || item.status === "confirmed" ? (
                  <button type="button" className="btn btn-ink" onClick={() => cancel.mutate(item.id)}>
                    Cancel
                  </button>
                ) : null}
              </div>
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h2 className="font-display text-3xl">Orders</h2>
        <ul className="mt-3 grid gap-3">
          {(orders.data?.data ?? []).map((item) => (
            <li key={item.id} className="panel p-4">
              <div className="flex items-baseline justify-between gap-3">
                <span className="font-display text-2xl">{item.reference}</span>
                <span>{naira(item.total)}</span>
              </div>
              <p className="text-xs tracking-widest text-muted uppercase">{item.status}</p>
              <p className="mt-2 text-sm text-muted">{item.items.map((line) => line.name).join(", ")}</p>
              {item.status === "pending" ? (
                <Link to="/checkout" search={{ reference: item.reference }} className="btn btn-copper mt-3">
                  Finish payment
                </Link>
              ) : null}
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}
