import { useQuery } from "@tanstack/react-query"
import { Link, useRouterState } from "@tanstack/react-router"
import type { ReactNode } from "react"

import { api } from "../lib/api"
import type { Cart, User } from "../lib/types"

const LINKS = [
  { to: "/shop", label: "Floor" },
  { to: "/services", label: "Menu" },
  { to: "/book", label: "Book" },
] as const

export function Chrome({ children }: { children: ReactNode }) {
  const path = useRouterState({ select: (state) => state.location.pathname })
  const cart = useQuery({
    queryKey: ["cart"],
    queryFn: () => api<Cart>("/api/cart"),
  })
  const me = useQuery({
    queryKey: ["me"],
    queryFn: () => api<User | null>("/api/auth/me"),
  })
  const count = cart.data?.data.count ?? 0
  const role = me.data?.data?.role
  const desk = role === "employee" || role === "manager" || role === "superadmin"

  return (
    <div className="min-h-dvh bg-parchment text-ink">
      <header className="sticky top-0 z-20 border-b border-line bg-parchment/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 md:px-8">
          <Link to="/" className="flex items-center gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-2xl bg-ink font-display text-lg text-parchment">
              L
            </span>
            <span className="leading-none">
              <span className="block font-display text-2xl">Liz X</span>
              <span className="text-xs tracking-widest text-muted uppercase">Beauty house</span>
            </span>
          </Link>
          <nav className="hidden items-center gap-6 md:flex">
            {LINKS.map((link) => (
              <Link
                key={link.to}
                to={link.to}
                className="text-sm"
                activeProps={{ className: "text-copper-deep" }}
              >
                {link.label}
              </Link>
            ))}
          </nav>
          <div className="flex items-center gap-2">
            <Link to="/account" className="btn btn-line hidden md:inline-flex">
              {me.data?.data ? me.data.data.name.split(" ")[0] : "Account"}
            </Link>
            {desk ? (
              <Link to="/admin" className="btn btn-ink hidden md:inline-flex">
                Desk
              </Link>
            ) : null}
            <Link to="/cart" className="btn btn-copper">
              Basket{count ? ` ${count}` : ""}
            </Link>
          </div>
        </div>
      </header>
      <main className="mx-auto min-h-[70vh] w-full max-w-6xl px-4 pt-6 pb-28 md:px-8 md:pb-16">
        {children}
      </main>
      <footer className="hidden border-t border-line md:block">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-8 py-6 text-sm text-muted">
          <span>Liz X · Old GRA, Port Harcourt</span>
          <span>Tue–Sat 9–6 · Sun 12–4 · Monday closed</span>
        </div>
      </footer>
      <nav className="fixed inset-x-0 bottom-0 z-20 grid grid-cols-5 border-t border-line bg-foam md:hidden">
        <Tab to="/" label="Home" active={path === "/"} />
        <Tab to="/shop" label="Floor" active={path.startsWith("/shop")} />
        <Tab to="/services" label="Menu" active={path.startsWith("/services")} />
        <Tab to="/book" label="Book" active={path.startsWith("/book")} />
        <Tab to={desk ? "/admin" : "/account"} label={desk ? "Desk" : "You"} active={path.startsWith("/account") || path.startsWith("/admin") || path.startsWith("/login")} />
      </nav>
    </div>
  )
}

function Tab({ to, label, active }: { to: "/" | "/shop" | "/services" | "/book" | "/account" | "/admin"; label: string; active: boolean }) {
  return (
    <Link
      to={to}
      className={`flex min-h-14 items-center justify-center text-xs tracking-wide ${active ? "text-copper-deep" : "text-muted"}`}
    >
      {label}
    </Link>
  )
}

export function Notice({ children }: { children: ReactNode }) {
  return <p className="text-sm text-copper-deep">{children}</p>
}

export function Quiet({ children }: { children: ReactNode }) {
  return <p className="text-sm text-muted">{children}</p>
}
