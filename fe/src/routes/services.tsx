import { useQuery } from "@tanstack/react-query"
import { Link, createFileRoute } from "@tanstack/react-router"

import { Quiet } from "../components/chrome"
import { api } from "../lib/api"
import { minutes, naira } from "../lib/format"
import type { Service } from "../lib/types"

export const Route = createFileRoute("/services")({
  component: Menu,
})

function Menu() {
  const services = useQuery({
    queryKey: ["services"],
    queryFn: () => api<Service[]>("/api/services"),
  })
  const rows = services.data?.data ?? []
  const groups = rows.reduce<Record<string, Service[]>>((acc, row) => {
    acc[row.category] = acc[row.category] ?? []
    acc[row.category].push(row)
    return acc
  }, {})

  return (
    <div>
      <p className="text-xs tracking-widest text-copper uppercase">The menu</p>
      <h1 className="mt-2 font-display text-5xl leading-none md:text-6xl">Chairs, priced in the open.</h1>
      <p className="mt-4 max-w-xl text-muted">
        Times include the finish. If a chair is taken, it will not pretend to be free.
      </p>
      {services.isLoading ? <Quiet>Reading the book…</Quiet> : null}
      <div className="mt-8 grid gap-10">
        {Object.entries(groups).map(([category, items]) => (
          <section key={category}>
            <h2 className="font-display text-3xl">{category}</h2>
            <ul className="mt-3">
              {items.map((service) => (
                <li key={service.id} className="grid gap-2 border-t border-line py-4 md:grid-cols-[1fr_auto_auto] md:items-center">
                  <span>
                    <span className="block font-display text-2xl leading-tight">{service.name}</span>
                    <span className="text-sm text-muted">{service.description}</span>
                  </span>
                  <span className="text-sm text-muted">{minutes(service.duration_minutes)} · {naira(service.price)}</span>
                  <Link to="/book" search={{ service: service.slug }} className="btn btn-ink">
                    Book
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </div>
  )
}
