import { useQuery } from "@tanstack/react-query"
import { Link, createFileRoute } from "@tanstack/react-router"

import { Quiet } from "../components/chrome"
import { api } from "../lib/api"
import { minutes, naira } from "../lib/format"
import type { Product, Service, Studio } from "../lib/types"

export const Route = createFileRoute("/")({
  component: Home,
})

function Home() {
  const studio = useQuery({
    queryKey: ["studio"],
    queryFn: () => api<Studio>("/api/studio"),
  })
  const services = useQuery({
    queryKey: ["services"],
    queryFn: () => api<Service[]>("/api/services"),
  })
  const products = useQuery({
    queryKey: ["products", "home"],
    queryFn: () => api<Product[]>("/api/products?limit=4"),
  })
  const menu = services.data?.data ?? []
  const floor = products.data?.data ?? []
  const house = studio.data?.data

  return (
    <div className="grid gap-16">
      <section className="grid items-end gap-8 md:grid-cols-12">
        <div className="md:col-span-7">
          <p className="text-xs tracking-widest text-copper uppercase">
            Beauty house · {house?.city ?? "Port Harcourt"}
          </p>
          <h1 className="mt-4 font-display text-6xl leading-[0.9] md:text-8xl">
            Fitted.
            <br />
            Finished.
            <br />
            Looked after.
          </h1>
          <p className="mt-6 max-w-md text-lg leading-relaxed text-muted">
            Wigs, revamps, lashes, and nails. The floor is stocked. The chairs are timed. Nothing here is a rush job.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/book" className="btn btn-copper">
              Book a chair
            </Link>
            <Link to="/shop" className="btn btn-line">
              Shop the floor
            </Link>
          </div>
        </div>
        <aside className="rounded-card bg-ink p-6 text-parchment md:col-span-5 md:p-8">
          <p className="text-xs tracking-widest text-copper uppercase">On the menu</p>
          {services.isLoading ? <Quiet>Setting the menu…</Quiet> : null}
          <ul className="mt-4">
            {menu.slice(0, 5).map((service) => (
              <li key={service.id} className="flex items-baseline justify-between gap-4 border-b border-white/10 py-3">
                <span>
                  <span className="block font-display text-2xl leading-none">{service.name}</span>
                  <span className="text-xs text-parchment/70">{minutes(service.duration_minutes)}</span>
                </span>
                <span className="shrink-0 text-sm">{naira(service.price)}</span>
              </li>
            ))}
          </ul>
          <Link to="/services" className="mt-5 inline-flex text-sm text-copper">
            See the whole menu
          </Link>
        </aside>
      </section>

      <section>
        <div className="flex items-end justify-between gap-4">
          <h2 className="font-display text-4xl">From the floor</h2>
          <Link to="/shop" className="text-sm text-copper-deep">
            All pieces
          </Link>
        </div>
        <div className="mt-6 grid gap-3 md:grid-cols-2">
          {floor.map((product, index) => (
            <Link
              key={product.id}
              to="/shop/$slug"
              params={{ slug: product.slug }}
              className="panel flex items-end justify-between gap-4 p-5"
            >
              <span>
                <span className="text-xs tracking-widest text-muted uppercase">
                  {String(index + 1).padStart(2, "0")} · {product.category}
                </span>
                <span className="mt-2 block font-display text-3xl leading-none">{product.name}</span>
              </span>
              <span className="text-sm">{naira(product.price)}</span>
            </Link>
          ))}
        </div>
      </section>

      <section className="grid gap-6 md:grid-cols-3">
        {[
          ["The unit", "Frontals, closures, and bobs. Counted stock, not a catalogue that lies."],
          ["The chair", "Installs, revamps, lashes, nails. Slots are real — a booked chair stays booked."],
          ["The desk", "Orders, inventory, and reminders live with the people who work the floor."],
        ].map(([title, copy]) => (
          <article key={title} className="border-t border-line pt-4">
            <h3 className="font-display text-3xl">{title}</h3>
            <p className="mt-2 text-sm leading-relaxed text-muted">{copy}</p>
          </article>
        ))}
      </section>

      <section className="rounded-card bg-foam p-6 md:p-10">
        <p className="text-xs tracking-widest text-copper uppercase">Visit</p>
        <h2 className="mt-3 max-w-xl font-display text-4xl leading-tight md:text-5xl">
          {house?.address ?? "14 Forces Avenue, Old GRA, Port Harcourt"}
        </h2>
        <p className="mt-4 text-muted">{house?.hours}</p>
        <Link to="/book" className="btn btn-ink mt-6">
          Take a chair
        </Link>
      </section>
    </div>
  )
}
