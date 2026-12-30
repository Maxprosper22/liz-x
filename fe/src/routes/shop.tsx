import { useQuery } from "@tanstack/react-query"
import { Link, createFileRoute } from "@tanstack/react-router"
import { useMemo, useState } from "react"

import { Notice, Quiet } from "../components/chrome"
import { api } from "../lib/api"
import { naira } from "../lib/format"
import type { Product } from "../lib/types"

export const Route = createFileRoute("/shop")({
  component: Shop,
})

function Shop() {
  const [category, setCategory] = useState("All")
  const [query, setQuery] = useState("")
  const products = useQuery({
    queryKey: ["products", query],
    queryFn: () => api<Product[]>(`/api/products?limit=50&q=${encodeURIComponent(query)}`),
  })
  const rows = products.data?.data ?? []
  const categories = useMemo(
    () => ["All", ...Array.from(new Set(rows.map((row) => row.category)))],
    [rows],
  )
  const visible = category === "All" ? rows : rows.filter((row) => row.category === category)

  return (
    <div>
      <p className="text-xs tracking-widest text-copper uppercase">The floor</p>
      <h1 className="mt-2 font-display text-5xl leading-none md:text-6xl">Pieces you can take today.</h1>
      <div className="mt-6 flex flex-col gap-3 md:flex-row md:items-center">
        <input
          className="field md:max-w-sm"
          placeholder="Search wigs, kits, gloss…"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <div className="flex gap-2 overflow-x-auto pb-1">
          {categories.map((item) => (
            <button
              key={item}
              type="button"
              className={item === category ? "btn btn-ink" : "btn btn-line"}
              onClick={() => setCategory(item)}
            >
              {item}
            </button>
          ))}
        </div>
      </div>
      {products.isLoading ? <Quiet>Bringing the floor out…</Quiet> : null}
      {products.isError ? <Notice>The floor list didn't load.</Notice> : null}
      <div className="mt-6 grid gap-3">
        {visible.map((product) => (
          <Link
            key={product.id}
            to="/shop/$slug"
            params={{ slug: product.slug }}
            className="panel grid grid-cols-[auto_1fr_auto] items-center gap-4 p-4"
          >
            <span className="grid h-14 w-14 place-items-center rounded-2xl bg-ink font-display text-parchment">
              {product.category.slice(0, 1)}
            </span>
            <span>
              <span className="text-xs tracking-widest text-muted uppercase">{product.category}</span>
              <span className="block font-display text-2xl leading-tight">{product.name}</span>
              <span className="text-xs text-muted">{product.stock} on the floor</span>
            </span>
            <span className="text-sm">{naira(product.price)}</span>
          </Link>
        ))}
      </div>
      {!products.isLoading && visible.length === 0 ? <Quiet>Nothing matches that.</Quiet> : null}
    </div>
  )
}
