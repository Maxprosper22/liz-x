import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { Link, createFileRoute } from "@tanstack/react-router"
import { useState } from "react"

import { Notice } from "../components/chrome"
import { api } from "../lib/api"
import { naira } from "../lib/format"
import type { Cart, Product } from "../lib/types"

export const Route = createFileRoute("/shop/$slug")({
  component: Piece,
})

function Piece() {
  const { slug } = Route.useParams()
  const client = useQueryClient()
  const [note, setNote] = useState("")
  const product = useQuery({
    queryKey: ["product", slug],
    queryFn: () => api<Product>(`/api/products/${slug}`),
  })
  const add = useMutation({
    mutationFn: (id: string) =>
      api<Cart>("/api/cart/items", {
        method: "POST",
        body: JSON.stringify({ product_id: id, quantity: 1 }),
      }),
    onSuccess: async () => {
      setNote("In the basket.")
      await client.invalidateQueries({ queryKey: ["cart"] })
    },
    onError: (error: Error) => setNote(error.message),
  })
  const piece = product.data?.data

  if (product.isLoading) return <p className="text-muted">Finding it…</p>
  if (!piece) return <Notice>That piece is not on the floor.</Notice>

  return (
    <article className="grid gap-8 md:grid-cols-12">
      <div className="rounded-card flex min-h-72 flex-col justify-between bg-ink p-6 text-parchment md:col-span-5">
        <span className="text-xs tracking-widest text-copper uppercase">{piece.category}</span>
        <span className="font-display text-5xl leading-none">{piece.name}</span>
      </div>
      <div className="md:col-span-7">
        <Link to="/shop" className="text-sm text-muted">
          Back to the floor
        </Link>
        <h1 className="mt-3 font-display text-5xl leading-none">{piece.name}</h1>
        <p className="mt-4 max-w-xl text-lg leading-relaxed text-muted">{piece.description}</p>
        <p className="mt-6 font-display text-4xl">{naira(piece.price)}</p>
        <p className="mt-1 text-sm text-muted">{piece.stock > 0 ? `${piece.stock} on the floor` : "Out"}</p>
        <p className="mt-1 text-sm text-muted">{piece.location}</p>
        <button
          type="button"
          className="btn btn-copper mt-6"
          disabled={piece.stock < 1 || add.isPending}
          onClick={() => add.mutate(piece.id)}
        >
          Add to basket
        </button>
        {note ? <p className="mt-3 text-sm">{note}</p> : null}
      </div>
    </article>
  )
}
