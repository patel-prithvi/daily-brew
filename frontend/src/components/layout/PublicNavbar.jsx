import { Coffee, Menu, MessageSquare, X } from 'lucide-react'
import { useState } from 'react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'

export default function PublicNavbar() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const location = useLocation()
  const navigate = useNavigate()

  function handleOurCoffeeClick(event) {
    setMobileOpen(false)

    if (location.pathname === '/') {
      event.preventDefault()
      const section = document.getElementById('our-coffee')
      if (section) {
        section.scrollIntoView({ behavior: 'smooth', block: 'start' })
      }
      return
    }

    event.preventDefault()
    navigate('/#our-coffee')
  }

  return (
    <header className="sticky top-0 z-40 shrink-0 border-b border-border bg-cream/95 backdrop-blur-sm">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-2.5 sm:px-6 lg:px-8">
        <Link
          to="/"
          onClick={() => setMobileOpen(false)}
          className="flex items-center gap-2 text-espresso transition-opacity hover:opacity-85"
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-md bg-espresso text-cream">
            <Coffee className="h-4 w-4" aria-hidden="true" />
          </span>
          <span className="font-display text-lg font-semibold tracking-tight">
            Daily Brew
          </span>
        </Link>

        {/* Desktop navigation */}
        <nav
          aria-label="Customer navigation"
          className="hidden items-center gap-7 md:flex"
        >
          <NavLink
            to="/"
            end
            className={({ isActive }) =>
              `text-sm font-medium transition-colors ${
                isActive
                  ? 'text-espresso underline decoration-coffee decoration-2 underline-offset-4'
                  : 'text-ink-muted hover:text-espresso'
              }`
            }
          >
            Home
          </NavLink>

          <a
            href="/#our-coffee"
            onClick={handleOurCoffeeClick}
            className="text-sm font-medium text-ink-muted transition-colors hover:text-espresso"
          >
            Our Coffee
          </a>

          <Link
            to="/brew-buddy"
            className="btn-base border border-espresso bg-espresso text-cream hover:bg-espresso-deep"
          >
            <MessageSquare className="h-4 w-4" aria-hidden="true" />
            <span>Brew Buddy</span>
          </Link>
        </nav>

        {/* Mobile menu toggle */}
        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-expanded={mobileOpen}
          aria-controls="mobile-public-nav"
          aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
          className="inline-flex h-10 w-10 items-center justify-center rounded-md border border-border-strong bg-surface text-espresso hover:bg-cream-muted md:hidden"
        >
          {mobileOpen ? (
            <X className="h-5 w-5" aria-hidden="true" />
          ) : (
            <Menu className="h-5 w-5" aria-hidden="true" />
          )}
        </button>
      </div>

      {/* Mobile navigation drawer */}
      {mobileOpen && (
        <nav
          id="mobile-public-nav"
          aria-label="Mobile customer navigation"
          className="border-t border-border bg-cream px-4 py-4 md:hidden"
        >
          <div className="flex flex-col gap-2">
            <NavLink
              to="/"
              end
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `rounded-md px-3 py-2.5 text-sm font-medium ${
                  isActive
                    ? 'bg-cream-muted text-espresso'
                    : 'text-ink-muted hover:bg-cream-muted hover:text-espresso'
                }`
              }
            >
              Home
            </NavLink>

            <a
              href="/#our-coffee"
              onClick={handleOurCoffeeClick}
              className="rounded-md px-3 py-2.5 text-sm font-medium text-ink-muted hover:bg-cream-muted hover:text-espresso"
            >
              Our Coffee
            </a>

            <Link
              to="/brew-buddy"
              onClick={() => setMobileOpen(false)}
              className="btn-base mt-1 w-full border border-espresso bg-espresso text-cream hover:bg-espresso-deep"
            >
              <MessageSquare className="h-4 w-4" aria-hidden="true" />
              <span>Brew Buddy</span>
            </Link>
          </div>
        </nav>
      )}
    </header>
  )
}
