import { useCallback, useEffect, useRef, useState } from 'react'
import { Outlet } from 'react-router-dom'
import SupportHeader from '../components/layout/SupportHeader'
import SupportSidebar from '../components/layout/SupportSidebar'

export default function SupportLayout() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const menuButtonRef = useRef(null)
  const closeButtonRef = useRef(null)
  const wasOpenRef = useRef(false)

  const closeDrawer = useCallback(() => {
    setMobileOpen(false)
  }, [])

  useEffect(() => {
    if (!mobileOpen) {
      if (wasOpenRef.current) {
        wasOpenRef.current = false
        menuButtonRef.current?.focus()
      }
      return
    }

    wasOpenRef.current = true
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'

    const focusTimer = window.setTimeout(() => {
      closeButtonRef.current?.focus()
    }, 0)

    function handleKeyDown(event) {
      if (event.key === 'Escape') {
        setMobileOpen(false)
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => {
      window.clearTimeout(focusTimer)
      window.removeEventListener('keydown', handleKeyDown)
      document.body.style.overflow = previousOverflow
    }
  }, [mobileOpen])

  return (
    <div className="flex min-h-screen bg-cream text-ink">
      <a
        href="#support-main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-espresso focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-cream"
      >
        Skip to main content
      </a>

      {/* Desktop persistent sidebar */}
      <aside className="hidden lg:sticky lg:top-0 lg:block lg:h-screen lg:w-64 lg:shrink-0">
        <SupportSidebar />
      </aside>

      {/* Mobile slide-over drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-espresso-deep/60"
            aria-hidden="true"
            onClick={closeDrawer}
          />
          <div
            id="support-mobile-drawer"
            role="dialog"
            aria-modal="true"
            aria-label="Support navigation"
            className="relative z-10 h-full w-72 max-w-[85vw] shadow-elevated"
          >
            <SupportSidebar
              showCloseButton
              closeButtonRef={closeButtonRef}
              onClose={closeDrawer}
              onNavigate={closeDrawer}
            />
          </div>
        </div>
      )}

      {/* Main workspace column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <SupportHeader
          mobileOpen={mobileOpen}
          onOpenMobile={() => setMobileOpen(true)}
          menuButtonRef={menuButtonRef}
        />

        <main
          id="support-main-content"
          className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8"
        >
          <Outlet />
        </main>
      </div>
    </div>
  )
}
