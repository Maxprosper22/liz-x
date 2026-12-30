import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useNavigate, createFileRoute } from "@tanstack/react-router"
import { useEffect, useState } from "react"

import { Notice, Quiet } from "../components/chrome"
import { api } from "../lib/api"
import { naira } from "../lib/format"
import type { Cart, Order, Payment, User } from "../lib/types"

export const Route = createFileRoute("/cart")({
  component: Basket,
})

function Basket() {
  const client = useQueryClient()
  const navigate = useNavigate()
  const cart = useQuery({ queryKey: ["cart"], queryFn: () => api<Cart>("/api/cart") })
  const me = useQuery({ queryKey: ["me"], queryFn: () => api<User | null>("/api/auth/me") })
  const [name, setName] = useState("")
  const [email, setEmail] = useState("")
  const [phone, setPhone] = useState("")
  const [note, setNote] = useState("")
  const [error, setError] = useState("")
  const basket = cart.data?.data

  useEffect(() => {
    const person = me.data?.data
    if (!person) return
    setName((value) => value || person.name)
    setEmail((value) => value || person.email)
    setPhone((value) => value || person.phone || "")
  }, [me.data])

  const update = useMutation({
    mutationFn: ({ id, quantity }: { id: string; quantity: number }) =>
      api<Cart>(`/api/cart/items/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ quantity }),
      }),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ["cart"] })
    },
  })

  const pay = useMutation({
    mutationFn: () =>
      api<{ order: Order; payment: Payment }>("/api/checkout", {
        method: "POST",
        body: JSON.stringify({ name, email, phone, note }),
      }),
    onSuccess: async (result) => {
      await client.invalidateQueries({ queryKey: ["cart"] })
      const url = result.data.payment.authorization_url
      if (url) {
        window.location.href = url
        return
      }
      await navigate({ to: "/checkout", search: { reference: result.data.payment.reference } })
    },
    onError: (err: Error) => setError(err.message),
  })

  return (
    <div className="grid gap-8 md:grid-cols-12">
      <div className="md:col-span-7">
        <p className="text-xs tracking-widest text-copper uppercase">Basket</p>
        <h1 className="mt-2 font-display text-5xl leading-none">What you're taking.</h1>
        {cart.isLoading ? <Quiet>Opening the basket…</Quiet> : null}
        <ul className="mt-6 grid gap-3">
          {(basket?.items ?? []).map((item) => (
            <li key={item.id} className="panel flex items-center justify-between gap-3 p-4">
              <span>
                <span className="block font-display text-2xl leading-tight">{item.name}</span>
                <span className="text-sm text-muted">{naira(item.unit_price)} · {item.kind}</span>
              </span>
              <span className="flex items-center gap-2">
                <button type="button" className="btn btn-line" onClick={() => update.mutate({ id: item.id, quantity: item.quantity - 1 })}>
                  −
                </button>
                <span className="w-6 text-center">{item.quantity}</span>
                <button type="button" className="btn btn-line" onClick={() => update.mutate({ id: item.id, quantity: item.quantity + 1 })}>
                  +
                </button>
              </span>
            </li>
          ))}
        </ul>
        {!cart.isLoading && (basket?.items.length ?? 0) === 0 ? (
          <Quiet>The basket is empty. The floor is not.</Quiet>
        ) : null}
      </div>
      <form
        className="panel grid h-fit gap-3 p-5 md:col-span-5"
        onSubmit={(event) => {
          event.preventDefault()
          pay.mutate()
        }}
      >
        <div className="flex items-baseline justify-between">
          <span className="text-sm text-muted">Total</span>
          <span className="font-display text-4xl">{naira(basket?.total ?? 0)}</span>
        </div>
        <input className="field" placeholder="Name" value={name} onChange={(event) => setName(event.target.value)} required />
        <input className="field" type="email" placeholder="Email" value={email} onChange={(event) => setEmail(event.target.value)} required />
        <input className="field" placeholder="Phone" value={phone} onChange={(event) => setPhone(event.target.value)} required />
        <textarea className="field" placeholder="Note for the desk" value={note} onChange={(event) => setNote(event.target.value)} />
        {error ? <Notice>{error}</Notice> : null}
        <button className="btn btn-copper" type="submit" disabled={!basket?.items.length || pay.isPending}>
          Pay with Paystack
        </button>
        <p className="text-xs text-muted">
          Without Paystack keys the desk simulates the charge so you can still walk the whole order.
        </p>
      </form>
    </div>
  )
}
