import { Coffee } from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'

export default function PublicFooter() {
  const location = useLocation()
  const navigate = useNavigate()

  function handleOurCoffeeClick(event) {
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
    <footer className="border-t border-border bg-cream-muted/70 text-ink">
      <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-8 sm:grid-cols-2 lg:grid-cols-3">
          <div className="space-y-3">
            <Link
              to="/"
              className="inline-flex items-center gap-2.5 text-espresso"
            >
              <span className="flex h-8 w-8 items-center justify-center rounded-md bg-espresso text-cream">
                <Coffee className="h-4 w-4" aria-hidden="true" />
              </span>
              <span className="font-display text-lg font-semibold tracking-tight">
                Daily Brew
              </span>
            </Link>
            <p className="max-w-xs text-sm leading-relaxed text-ink-muted">
              Thoughtfully roasted coffee, ready-to-drink cold brews, and clear
              brewing guidance for everyday mornings.
            </p>
          </div>

          <div>
            <h2 className="text-xs font-semibold uppercase tracking-wider text-espresso">
              Explore
            </h2>
            <ul className="mt-3 space-y-2.5 text-sm">
              <li>
                <Link
                  to="/"
                  className="text-ink-muted transition-colors hover:text-espresso"
                >
                  Home
                </Link>
              </li>
              <li>
                <a
                  href="/#our-coffee"
                  onClick={handleOurCoffeeClick}
                  className="text-ink-muted transition-colors hover:text-espresso"
                >
                  Our Coffee
                </a>
              </li>
              <li>
                <Link
                  to="/brew-buddy"
                  className="text-ink-muted transition-colors hover:text-espresso"
                >
                  Brew Buddy
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h2 className="text-xs font-semibold uppercase tracking-wider text-espresso">
              Operations
            </h2>
            <ul className="mt-3 space-y-2.5 text-sm">
              <li>
                <Link
                  to="/support"
                  className="text-ink-muted transition-colors hover:text-espresso"
                >
                  Staff Portal
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col gap-2 border-t border-border pt-6 text-xs text-ink-muted sm:flex-row sm:items-center sm:justify-between">
          <p>&copy; 2026 Daily Brew. All rights reserved.</p>
          <p>Demonstration project — Daily Brew AI &amp; Customer Support Platform.</p>
        </div>
      </div>
    </footer>
  )
}
