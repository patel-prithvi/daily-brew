import { CalendarClock, Menu } from 'lucide-react'
import { useLocation } from 'react-router-dom'

const ROUTE_TITLES = {
  '/support': 'Overview',
  '/support/orders': 'Orders',
  '/support/tickets': 'Support Tickets',
  '/support/analytics': 'AI Performance',
}

export default function SupportHeader({
  mobileOpen,
  onOpenMobile,
  menuButtonRef,
}) {
  const location = useLocation()
  const normalizedPath = location.pathname.replace(/\/+$/, '') || '/support'
  const pageTitle = ROUTE_TITLES[normalizedPath] || 'Support Operations'

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-surface/95 backdrop-blur-sm">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3.5 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          <button
            ref={menuButtonRef}
            type="button"
            onClick={onOpenMobile}
            aria-expanded={mobileOpen}
            aria-controls="support-mobile-drawer"
            aria-label="Open support navigation"
            className="inline-flex h-10 w-10 items-center justify-center rounded-md border border-border-strong bg-surface text-espresso hover:bg-cream-muted lg:hidden"
          >
            <Menu className="h-5 w-5" aria-hidden="true" />
          </button>

          <div>
            <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">
              Support Operations
            </p>
            <h1 className="text-lg font-semibold tracking-tight text-espresso sm:text-xl">
              {pageTitle}
            </h1>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="inline-flex items-center rounded-sm border border-border bg-cream-muted px-2.5 py-1 font-medium text-espresso">
            Demo workspace
          </span>

          <span className="inline-flex items-center gap-1.5 rounded-sm border border-border bg-cream px-2.5 py-1 text-ink-muted">
            <CalendarClock
              className="h-3.5 w-3.5 shrink-0 text-coffee"
              aria-hidden="true"
            />
            <span>Dataset snapshot: 11 December 2026, 08:00 IST</span>
          </span>
        </div>
      </div>
    </header>
  )
}
