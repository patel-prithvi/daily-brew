import {
  ArrowLeft,
  BarChart3,
  Coffee,
  LayoutDashboard,
  MessageSquareText,
  Package,
  Users,
  X,
} from 'lucide-react'
import { Link, NavLink } from 'react-router-dom'

const SUPPORT_NAV_ITEMS = [
  { to: '/support', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/support/orders', label: 'Orders', icon: Package, end: false },
  {
    to: '/support/tickets',
    label: 'Support Tickets',
    icon: MessageSquareText,
    end: false,
  },
  {
    to: '/support/analytics',
    label: 'AI Performance',
    icon: BarChart3,
    end: false,
  },
]

export default function SupportSidebar({
  onNavigate,
  showCloseButton = false,
  onClose,
  closeButtonRef,
}) {
  return (
    <div className="flex h-full flex-col bg-espresso text-cream">
      {/* Brand header */}
      <div className="flex items-center justify-between gap-3 border-b border-latte/15 px-5 py-4">
        <Link
          to="/support"
          onClick={onNavigate}
          className="flex items-center gap-2.5 text-cream transition-opacity hover:opacity-90"
        >
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-coffee text-cream">
            <Coffee className="h-4 w-4" aria-hidden="true" />
          </span>
          <span className="font-display text-lg font-semibold tracking-tight">
            Daily Brew
          </span>
        </Link>

        {showCloseButton && (
          <button
            ref={closeButtonRef}
            type="button"
            onClick={onClose}
            aria-label="Close support navigation"
            className="inline-flex h-10 w-10 items-center justify-center rounded-md border border-latte/25 text-cream hover:bg-espresso-deep"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        )}
      </div>

      {/* Navigation */}
      <div className="flex-1 overflow-y-auto px-3 py-5">
        <p className="px-3 text-[11px] font-semibold uppercase tracking-[0.16em] text-latte/75">
          SUPPORT WORKSPACE
        </p>

        <nav aria-label="Support workspace navigation" className="mt-3 space-y-1">
          {SUPPORT_NAV_ITEMS.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={onNavigate}
                className={({ isActive }) =>
                  `flex min-h-11 items-center gap-3 rounded-md px-3 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-coffee text-cream shadow-card'
                      : 'text-latte hover:bg-espresso-deep hover:text-cream'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </NavLink>
            )
          })}
        </nav>
      </div>

      {/* Footer / workspace identity */}
      <div className="space-y-3 border-t border-latte/15 px-4 py-4">
        <Link
          to="/"
          onClick={onNavigate}
          className="flex min-h-10 items-center gap-2.5 rounded-md px-2.5 py-2 text-sm font-medium text-latte transition-colors hover:bg-espresso-deep hover:text-cream"
        >
          <ArrowLeft className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>Back to website</span>
        </Link>

        <div className="flex items-center gap-3 rounded-md border border-latte/15 bg-espresso-deep/80 px-3 py-2.5">
          <div
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-coffee/30 text-latte"
            aria-hidden="true"
          >
            <Users className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-xs font-semibold text-cream">
              Support Team
            </p>
            <p className="truncate text-[11px] text-latte/80">
              Demo workspace
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
