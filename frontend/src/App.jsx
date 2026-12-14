import { BrowserRouter, Route, Routes } from 'react-router-dom'
import PublicLayout from './layouts/PublicLayout'
import SupportLayout from './layouts/SupportLayout'
import AIPerformancePage from './pages/AIPerformancePage'
import BrewBuddyPage from './pages/BrewBuddyPage'
import HomePage from './pages/HomePage'
import NotFoundPage from './pages/NotFoundPage'
import OrderManagementPage from './pages/OrderManagementPage'
import SupportDashboardPage from './pages/SupportDashboardPage'
import SupportTicketsPage from './pages/SupportTicketsPage'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/"
          element={
            <PublicLayout>
              <HomePage />
            </PublicLayout>
          }
        />
        <Route
          path="/brew-buddy"
          element={
            <PublicLayout hideFooter fullHeight>
              <BrewBuddyPage />
            </PublicLayout>
          }
        />
        <Route path="/support" element={<SupportLayout />}>
          <Route index element={<SupportDashboardPage />} />
          <Route path="orders" element={<OrderManagementPage />} />
          <Route path="tickets" element={<SupportTicketsPage />} />
          <Route path="analytics" element={<AIPerformancePage />} />
        </Route>
        <Route
          path="*"
          element={
            <PublicLayout>
              <NotFoundPage />
            </PublicLayout>
          }
        />
      </Routes>
    </BrowserRouter>
  )
}

export default App
