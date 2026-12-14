import PublicFooter from '../components/layout/PublicFooter'
import PublicNavbar from '../components/layout/PublicNavbar'

export default function PublicLayout({
  children,
  hideFooter = false,
  fullHeight = false,
}) {
  return (
    <div
      className={`flex flex-col bg-cream text-ink ${
        fullHeight ? 'h-[100dvh] overflow-hidden' : 'min-h-screen'
      }`}
    >
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-espresso focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-cream"
      >
        Skip to main content
      </a>

      <PublicNavbar />

      <main
        id="main-content"
        className={
          fullHeight
            ? 'flex min-h-0 flex-1 flex-col overflow-hidden'
            : 'flex-1'
        }
      >
        {children}
      </main>

      {!hideFooter && <PublicFooter />}
    </div>
  )
}
