import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { Link, createFileRoute } from "@tanstack/react-router"
import { useState } from "react"

import { Notice, Quiet } from "../components/chrome"
import { api } from "../lib/api"
import { naira, when } from "../lib/format"
import type { Appointment, Order, Product, Role, Service, User } from "../lib/types"

export const Route = createFileRoute("/admin")({
  component: Desk,
})

type Tab = "orders" | "chairs" | "floor" | "people"

function Desk() {
  const me = useQuery({ queryKey: ["me"], queryFn: () => api<User | null>("/api/auth/me") })
  const person = me.data?.data
  const [tab, setTab] = useState<Tab>("orders")
  const staff = person && ["employee", "manager", "superadmin"].includes(person.role)

  if (me.isLoading) return <Quiet>Opening the desk…</Quiet>
  if (!staff) {
    return (
      <div>
        <h1 className="font-display text-5xl leading-none">The desk is for the house.</h1>
        <p className="mt-3 text-muted">Sign in as Adaeze, Nneka, or Chichi.</p>
        <Link to="/login" className="btn btn-copper mt-6">
          Staff sign in
        </Link>
      </div>
    )
  }

  return (
    <div>
      <p className="text-xs tracking-widest text-copper uppercase">{person.title || person.role}</p>
      <h1 className="mt-2 font-display text-5xl leading-none">Studio desk</h1>
      <Overview />
      <div className="mt-6 flex gap-2 overflow-x-auto">
        {(
          [
            ["orders", "Orders"],
            ["chairs", "Chairs"],
            ["floor", "Floor"],
            ["people", "People"],
          ] as const
        ).map(([id, label]) => (
          <button key={id} type="button" className={tab === id ? "btn btn-ink" : "btn btn-line"} onClick={() => setTab(id)}>
            {label}
          </button>
        ))}
      </div>
      <div className="mt-6">
        {tab === "orders" ? <Orders /> : null}
        {tab === "chairs" ? <Chairs /> : null}
        {tab === "floor" ? <Floor role={person.role} /> : null}
        {tab === "people" ? <People role={person.role} /> : null}
      </div>
    </div>
  )
}

function Overview() {
  const stats = useQuery({
    queryKey: ["overview"],
    queryFn: () =>
      api<{ revenue_paid: number; upcoming_chairs: number; low_stock: number; orders_paid: number }>(
        "/api/admin/overview",
      ),
  })
  const data = stats.data?.data
  if (!data) return null
  return (
    <div className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-4">
      {[
        ["Taken", naira(data.revenue_paid)],
        ["Paid orders", String(data.orders_paid)],
        ["Chairs ahead", String(data.upcoming_chairs)],
        ["Low stock", String(data.low_stock)],
      ].map(([label, value]) => (
        <div key={label} className="panel p-4">
          <p className="text-xs tracking-widest text-muted uppercase">{label}</p>
          <p className="mt-2 font-display text-3xl">{value}</p>
        </div>
      ))}
    </div>
  )
}

function Orders() {
  const client = useQueryClient()
  const orders = useQuery({ queryKey: ["orders"], queryFn: () => api<Order[]>("/api/orders") })
  const patch = useMutation({
    mutationFn: ({ reference, status }: { reference: string; status: string }) =>
      api<Order>(`/api/orders/${reference}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      }),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ["orders"] })
      await client.invalidateQueries({ queryKey: ["overview"] })
    },
  })
  return (
    <ul className="grid gap-3">
      {(orders.data?.data ?? []).map((order) => (
        <li key={order.id} className="panel grid gap-2 p-4 md:grid-cols-[1fr_auto]">
          <div>
            <p className="font-display text-2xl">{order.reference}</p>
            <p className="text-sm text-muted">
              {order.customer_name} · {naira(order.total)} · {order.items.map((item) => item.name).join(", ")}
            </p>
          </div>
          <select
            className="field md:w-44"
            value={order.status}
            onChange={(event) => patch.mutate({ reference: order.reference, status: event.target.value })}
          >
            {["pending", "paid", "fulfilled", "cancelled", "failed"].map((status) => (
              <option key={status} value={status}>
                {status}
              </option>
            ))}
          </select>
        </li>
      ))}
    </ul>
  )
}

function Chairs() {
  const client = useQueryClient()
  const rows = useQuery({ queryKey: ["appointments"], queryFn: () => api<Appointment[]>("/api/appointments") })
  const run = useMutation({
    mutationFn: () => api<{ sent: number }>("/api/admin/reminders/run", { method: "POST" }),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ["reminders"] })
    },
  })
  const patch = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      api<Appointment>(`/api/appointments/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      }),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ["appointments"] })
    },
  })
  return (
    <div className="grid gap-3">
      <button type="button" className="btn btn-line w-fit" onClick={() => run.mutate()}>
        Run reminders now{run.data ? ` · sent ${run.data.data.sent}` : ""}
      </button>
      {(rows.data?.data ?? []).map((row) => (
        <div key={row.id} className="panel grid gap-2 p-4 md:grid-cols-[1fr_auto]">
          <div>
            <p className="font-display text-2xl">{row.service?.name}</p>
            <p className="text-sm text-muted">
              {row.customer_name} · {when(row.starts_at)} · {row.staff?.name}
            </p>
          </div>
          <select
            className="field md:w-44"
            value={row.status}
            onChange={(event) => patch.mutate({ id: row.id, status: event.target.value })}
          >
            {["requested", "confirmed", "completed", "cancelled", "no_show"].map((status) => (
              <option key={status} value={status}>
                {status}
              </option>
            ))}
          </select>
        </div>
      ))}
    </div>
  )
}

function Floor({ role }: { role: Role }) {
  const client = useQueryClient()
  const manager = role === "manager" || role === "superadmin"
  const products = useQuery({
    queryKey: ["products", "desk"],
    queryFn: () => api<Product[]>("/api/products?limit=100&all=1"),
  })
  const services = useQuery({
    queryKey: ["services", "desk"],
    queryFn: () => api<Service[]>("/api/services?all=1"),
  })
  const [form, setForm] = useState({ name: "", category: "Wigs", price: "10000", stock: "1", description: "" })
  const [error, setError] = useState("")
  const create = useMutation({
    mutationFn: () =>
      api<Product>("/api/products", {
        method: "POST",
        body: JSON.stringify({
          name: form.name,
          category: form.category,
          price: Number(form.price),
          stock: Number(form.stock),
          description: form.description,
        }),
      }),
    onSuccess: async () => {
      setForm({ ...form, name: "", description: "" })
      setError("")
      await client.invalidateQueries({ queryKey: ["products"] })
    },
    onError: (err: Error) => setError(err.message),
  })
  const stock = useMutation({
    mutationFn: ({ id, value }: { id: string; value: number }) =>
      api<Product>(`/api/products/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ stock: value }),
      }),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ["products"] })
      await client.invalidateQueries({ queryKey: ["overview"] })
    },
  })

  return (
    <div className="grid gap-8">
      {manager ? (
        <form
          className="panel grid gap-3 p-4 md:grid-cols-2"
          onSubmit={(event) => {
            event.preventDefault()
            create.mutate()
          }}
        >
          <p className="font-display text-2xl md:col-span-2">Add a piece</p>
          <input className="field" placeholder="Name" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} required />
          <input className="field" placeholder="Category" value={form.category} onChange={(event) => setForm({ ...form, category: event.target.value })} required />
          <input className="field" inputMode="numeric" placeholder="Price" value={form.price} onChange={(event) => setForm({ ...form, price: event.target.value })} required />
          <input className="field" inputMode="numeric" placeholder="Stock" value={form.stock} onChange={(event) => setForm({ ...form, stock: event.target.value })} required />
          <textarea className="field md:col-span-2" placeholder="What it is" value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} />
          {error ? <Notice>{error}</Notice> : null}
          <button className="btn btn-copper md:col-span-2" type="submit">
            Put it on the floor
          </button>
        </form>
      ) : (
        <Quiet>Stylists can see the floor. Managers change it.</Quiet>
      )}
      <ul className="grid gap-2">
        {(products.data?.data ?? []).map((product) => (
          <li key={product.id} className="flex items-center justify-between gap-3 border-t border-line py-3">
            <span>
              <span className="block">{product.name}</span>
              <span className="text-xs text-muted">{product.category} · {naira(product.price)}{product.active ? "" : " · retired"}</span>
            </span>
            {manager ? (
              <input
                className="field w-20"
                type="number"
                defaultValue={product.stock}
                onBlur={(event) => {
                  const value = Number(event.target.value)
                  if (Number.isFinite(value) && value !== product.stock) stock.mutate({ id: product.id, value })
                }}
              />
            ) : (
              <span className="text-sm">{product.stock}</span>
            )}
          </li>
        ))}
      </ul>
      <h2 className="font-display text-3xl">Menu</h2>
      <ul>
        {(services.data?.data ?? []).map((service) => (
          <li key={service.id} className="flex justify-between gap-3 border-t border-line py-3 text-sm">
            <span>{service.name}</span>
            <span className="text-muted">{naira(service.price)} · {service.duration_minutes}m</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

function People({ role }: { role: Role }) {
  const client = useQueryClient()
  const people = useQuery({
    queryKey: ["users"],
    queryFn: () => api<User[]>("/api/admin/users"),
    enabled: role === "manager" || role === "superadmin",
  })
  const patch = useMutation({
    mutationFn: ({ id, next }: { id: string; next: Role }) =>
      api<User>(`/api/admin/users/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ role: next }),
      }),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ["users"] })
    },
  })
  if (role === "employee") return <Quiet>The book of people is for managers.</Quiet>
  return (
    <ul className="grid gap-2">
      {(people.data?.data ?? []).map((person) => (
        <li key={person.id} className="panel flex flex-wrap items-center justify-between gap-3 p-4">
          <span>
            <span className="block font-display text-2xl">{person.name}</span>
            <span className="text-sm text-muted">{person.email}{person.title ? ` · ${person.title}` : ""}</span>
          </span>
          {role === "superadmin" ? (
            <select
              className="field w-40"
              value={person.role}
              onChange={(event) => patch.mutate({ id: person.id, next: event.target.value as Role })}
            >
              {["customer", "employee", "manager", "superadmin"].map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          ) : (
            <span className="text-xs tracking-widest text-muted uppercase">{person.role}</span>
          )}
        </li>
      ))}
      {people.isError ? <Notice>Could not open the book.</Notice> : null}
    </ul>
  )
}
