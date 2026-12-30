import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { Link, createFileRoute } from "@tanstack/react-router"
import { useEffect, useRef } from "react"

import { Notice, Quiet } from "../components/chrome"
import { api } from "../lib/api"
import { naira } from "../lib/format"
import type { Order } from "../lib/types"

export const Route = createFileRoute("/checkout")({
  validateSearch: (search: Record<string, unknown>) => ({
    reference: typeof search.reference === "string" ? search.reference : "",
  }),
  component: Checkout,
})

function Checkout() {
  const { reference } = Route.useSearch()
  const client = useQueryClient()
  const order = useQuery({
    queryKey: ["order", reference],
    enabled: Boolean(reference),
    queryFn: () => api<Order>(`/api/orders/${reference}`),
  })
  const verify = useMutation({
    mutationFn: () =>
      api<Order>("/api/payments/verify", {
        method: "POST",
        body: JSON.stringify({ reference }),
      }),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ["order", reference] })
      await client.invalidateQueries({ queryKey: ["orders"] })
    },
  })

  const current = order.data?.data
  const verifyRef = useRef(verify)
  verifyRef.current = verify
  useEffect(() => {
    if (!current || current.status !== "pending" || current.demo) return
    verifyRef.current.mutate()
  }, [current])

  if (!reference) {
    return <Notice>No order to settle.</Notice>
  }

  return (
    <div className="max-w-xl">
      <p className="text-xs tracking-widest text-copper uppercase">Checkout</p>
      <h1 className="mt-2 font-display text-5xl leading-none">
        {current?.reference ?? reference}
      </h1>
      {order.isLoading ? <Quiet>Pulling the ticket…</Quiet> : null}
      {order.isError ? <Notice>That ticket was not found.</Notice> : null}
      {current ? (
        <>
          <p className="mt-4 text-lg">{naira(current.total)}</p>
          <ul className="mt-4 grid gap-2">
            {current.items.map((item) => (
              <li key={item.id} className="flex justify-between border-t border-line py-2 text-sm">
                <span>{item.quantity} × {item.name}</span>
                <span>{naira(item.unit_price * item.quantity)}</span>
              </li>
            ))}
          </ul>
          <p className="mt-4 text-sm uppercase tracking-widest text-muted">{current.status}</p>
          {current.demo && current.status === "pending" ? (
            <div className="panel mt-6 p-4">
              <p className="font-display text-2xl">Desk simulation</p>
              <p className="mt-2 text-sm text-muted">
                Paystack keys are not on this desk. Confirming marks the order paid and takes the stock.
              </p>
              <button type="button" className="btn btn-copper mt-4" onClick={() => verify.mutate()} disabled={verify.isPending}>
                Confirm payment
              </button>
            </div>
          ) : null}
          {current.status === "paid" || current.status === "fulfilled" ? (
            <p className="mt-6 text-good">Paid. The desk has it.</p>
          ) : null}
          {verify.isError ? <Notice>{(verify.error as Error).message}</Notice> : null}
          <Link to="/account" className="btn btn-line mt-6">
            See your orders
          </Link>
        </>
      ) : null}
    </div>
  )
}
