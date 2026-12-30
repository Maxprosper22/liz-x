import { Link, Outlet, createRootRoute } from "@tanstack/react-router"

import { Chrome } from "../components/chrome"
import "../styles.css"

export const Route = createRootRoute({
  component: () => (
    <Chrome>
      <Outlet />
    </Chrome>
  ),
  notFoundComponent: () => (
    <div className="py-16">
      <p className="text-xs tracking-widest text-copper uppercase">Missing</p>
      <h1 className="mt-3 font-display text-5xl leading-none">That page left the floor.</h1>
      <Link to="/" className="btn btn-ink mt-8">
        Back to the house
      </Link>
    </div>
  ),
})
