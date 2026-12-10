import { BrowserRouter, NavLink, Route, Routes } from 'react-router-dom'
import AIPerformancePage from './pages/AIPerformancePage'
import BrewBuddyPage from './pages/BrewBuddyPage'
import HomePage from './pages/HomePage'
import NotFoundPage from './pages/NotFoundPage'
import OrderManagementPage from './pages/OrderManagementPage'
import SupportDashboardPage from './pages/SupportDashboardPage'
import SupportTicketsPage from './pages/SupportTicketsPage'

const NAV_LINKS = [
  { to: '/', label: 'Home', end: true },
  { to: '/brew-buddy', label: 'Brew Buddy' },
  { to: '/support', label: 'Support Dashboard', end: true },
  { to: '/support/orders', label: 'Order Management' },
  { to: '/support/tickets', label: 'Support Tickets' },
  { to: '/support/analytics', label: 'AI Performance' },
]

function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-white text-gray-900">
        <header className="border-b px-4 py-3 sm:px-6">
          <nav
            aria-label="Primary navigation"
            className="mx-auto flex max-w-5xl flex-wrap items-center gap-3"
          >
            {NAV_LINKS.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.end}
                className={({ isActive }) =>
                  `rounded px-2.5 py-1 text-sm ${
                    isActive
                      ? 'bg-gray-900 text-white'
                      : 'text-gray-700 hover:bg-gray-100'
                  }`
                }
              >
                {link.label}
              </NavLink>
            ))}
          </nav>
        </header>

        <main className="mx-auto max-w-5xl px-4 py-6 sm:px-6">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/brew-buddy" element={<BrewBuddyPage />} />
            <Route path="/support" element={<SupportDashboardPage />} />
            <Route path="/support/orders" element={<OrderManagementPage />} />
            <Route path="/support/tickets" element={<SupportTicketsPage />} />
            <Route path="/support/analytics" element={<AIPerformancePage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}

export default App
