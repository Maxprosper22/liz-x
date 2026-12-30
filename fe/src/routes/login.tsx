import { useMutation, useQueryClient } from "@tanstack/react-query"
import { Link, createFileRoute, useNavigate } from "@tanstack/react-router"
import { useState } from "react"

import { Notice } from "../components/chrome"
import { api, setToken } from "../lib/api"
import type { User } from "../lib/types"

const DESK = [
  ["Adaeze · founder", "ada@lizx.studio", "chair-ada"],
  ["Nneka · manager", "nneka@lizx.studio", "chair-nneka"],
  ["Chichi · stylist", "chichi@lizx.studio", "chair-chichi"],
  ["Amaka · guest", "amaka@lizx.studio", "chair-amaka"],
] as const

export const Route = createFileRoute("/login")({
  component: Login,
})

function Login() {
  const navigate = useNavigate()
  const client = useQueryClient()
  const [mode, setMode] = useState<"in" | "up">("in")
  const [name, setName] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [phone, setPhone] = useState("")
  const [error, setError] = useState("")

  const submit = useMutation({
    mutationFn: () => {
      if (mode === "in") {
        return api<{ user: User; token: string }>("/api/auth/login", {
          method: "POST",
          body: JSON.stringify({ email, password }),
        })
      }
      return api<{ user: User; token: string }>("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({ name, email, password, phone }),
      })
    },
    onSuccess: async (result) => {
      setToken(result.data.token)
      await client.invalidateQueries({ queryKey: ["me"] })
      await client.invalidateQueries({ queryKey: ["cart"] })
      const role = result.data.user.role
      const desk = role === "employee" || role === "manager" || role === "superadmin"
      await navigate({ to: desk ? "/admin" : "/account" })
    },
    onError: (err: Error) => setError(err.message),
  })

  return (
    <div className="grid gap-8 md:grid-cols-12">
      <div className="md:col-span-6">
        <p className="text-xs tracking-widest text-copper uppercase">{mode === "in" ? "Sign in" : "Join"}</p>
        <h1 className="mt-2 font-display text-5xl leading-none">
          {mode === "in" ? "Your chair card." : "Open a card."}
        </h1>
        <form
          className="mt-6 grid gap-3"
          onSubmit={(event) => {
            event.preventDefault()
            submit.mutate()
          }}
        >
          {mode === "up" ? (
            <input className="field" placeholder="Name" value={name} onChange={(event) => setName(event.target.value)} required />
          ) : null}
          <input className="field" type="email" placeholder="Email" value={email} onChange={(event) => setEmail(event.target.value)} required />
          <input className="field" type="password" placeholder="Password" value={password} onChange={(event) => setPassword(event.target.value)} required minLength={8} />
          {mode === "up" ? (
            <input className="field" placeholder="Phone" value={phone} onChange={(event) => setPhone(event.target.value)} />
          ) : null}
          {error ? <Notice>{error}</Notice> : null}
          <button className="btn btn-ink" type="submit" disabled={submit.isPending}>
            {mode === "in" ? "Enter" : "Create card"}
          </button>
          <button
            type="button"
            className="text-left text-sm text-copper-deep"
            onClick={() => setMode(mode === "in" ? "up" : "in")}
          >
            {mode === "in" ? "New here? Open a card." : "Already have a card? Sign in."}
          </button>
        </form>
      </div>
      <aside className="panel p-5 md:col-span-6">
        <p className="text-xs tracking-widest text-muted uppercase">Preview desk keys</p>
        <p className="mt-2 text-sm text-muted">
          These are seeded accounts so you can walk the floor, a guest order, and the desk without inventing a password.
        </p>
        <div className="mt-4 grid gap-2">
          {DESK.map(([label, mail, secret]) => (
            <button
              key={mail}
              type="button"
              className="btn btn-line justify-between"
              onClick={() => {
                setMode("in")
                setEmail(mail)
                setPassword(secret)
              }}
            >
              <span>{label}</span>
              <span className="text-muted">{secret}</span>
            </button>
          ))}
        </div>
        <Link to="/" className="mt-4 inline-flex text-sm text-muted">
          Not now
        </Link>
      </aside>
    </div>
  )
}
