import {
  ArrowRight,
  CheckCircle2,
  Coffee,
  MessageSquare,
  Sparkles,
  ThermometerSnowflake,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import heroCoffeeImg from '../assets/hero-coffee.jpg'
import { COFFEE_PRODUCTS } from '../data/products'
import { getHealth } from '../services/api'
import { formatCurrencyINR } from '../utils/formatters'

const BRAND_HIGHLIGHTS = [
  {
    icon: Coffee,
    title: 'Thoughtfully brewed',
    description:
      'Clear brewing ratios and serving guidance for cold brew, whole beans, and instant coffee.',
  },
  {
    icon: ThermometerSnowflake,
    title: 'Quality coffee',
    description:
      'Simple storage practices to keep every bottle chilled and every roast fresh.',
  },
  {
    icon: Sparkles,
    title: 'AI-powered guidance',
    description:
      'Instant, knowledge-grounded answers on brewing, storage, products, and orders.',
  },
]

const BREW_BUDDY_CAPABILITIES = [
  'Brewing guidance',
  'Coffee storage information',
  'Product questions',
  'Order-related support guidance',
]

export default function HomePage() {
  const location = useLocation()
  const [healthState, setHealthState] = useState({
    loading: true,
    data: null,
    error: null,
  })

  useEffect(() => {
    if (location.hash === '#our-coffee') {
      const section = document.getElementById('our-coffee')
      if (section) {
        section.scrollIntoView({ behavior: 'smooth', block: 'start' })
      }
    }
  }, [location.hash])

  useEffect(() => {
    const controller = new AbortController()

    async function checkBackend() {
      try {
        const data = await getHealth(controller.signal)
        setHealthState({ loading: false, data, error: null })
      } catch (err) {
        if (err.name === 'AbortError') return
        setHealthState({
          loading: false,
          data: null,
          error: err.message || 'Unable to reach backend',
        })
      }
    }

    checkBackend()
    return () => controller.abort()
  }, [])

  function scrollToCoffee() {
    const section = document.getElementById('our-coffee')
    if (section) {
      section.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }

  return (
    <div className="pb-16 sm:pb-8">
      {/* Hero section */}
      <section className="mx-auto max-w-6xl px-4 pb-12 pt-8 sm:px-6 sm:pb-16 sm:pt-12 lg:px-8 lg:py-20">
        <div className="grid items-center gap-10 lg:grid-cols-12 lg:gap-12">
          <div className="space-y-6 lg:col-span-6">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-coffee">
              YOUR DAILY COFFEE RITUAL
            </p>
            <h1 className="font-display text-3xl font-semibold leading-tight tracking-tight text-espresso sm:text-4xl lg:text-5xl">
              Good coffee. Better mornings.
            </h1>
            <p className="max-w-lg text-base leading-relaxed text-ink-muted sm:text-lg">
              From chilled ready-to-drink cold brew to whole roasted beans and
              everyday instant coffee, craft a calmer morning ritual with clear
              guidance at every step.
            </p>
            <div className="flex flex-wrap items-center gap-4 pt-1">
              <button
                type="button"
                onClick={scrollToCoffee}
                className="btn-base border border-espresso bg-espresso px-5 py-2.5 text-cream hover:bg-espresso-deep"
              >
                <span>Explore our coffee</span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </button>

              <Link
                to="/brew-buddy"
                className="btn-base border border-border-strong bg-surface px-5 py-2.5 text-espresso hover:bg-cream-muted"
              >
                <MessageSquare className="h-4 w-4" aria-hidden="true" />
                <span>Meet Brew Buddy</span>
              </Link>
            </div>
          </div>

          <div className="lg:col-span-6">
            <div className="overflow-hidden rounded-xl border border-border bg-cream-muted shadow-elevated">
              <img
                src={heroCoffeeImg}
                alt="Editorial composition of a ceramic coffee cup and iced cold brew on a warm stone and oak table"
                className="aspect-[4/3] w-full object-cover"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Brand highlights */}
      <section
        aria-label="Brand highlights"
        className="border-y border-border bg-surface/80"
      >
        <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
          <div className="grid gap-8 md:grid-cols-3">
            {BRAND_HIGHLIGHTS.map((item) => {
              const Icon = item.icon
              return (
                <div key={item.title} className="flex items-start gap-4">
                  <div
                    className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md bg-cream-muted text-espresso"
                    aria-hidden="true"
                  >
                    <Icon className="h-5 w-5" />
                  </div>
                  <div className="min-w-0">
                    <h2 className="text-sm font-semibold text-espresso">
                      {item.title}
                    </h2>
                    <p className="mt-1 text-sm leading-relaxed text-ink-muted">
                      {item.description}
                    </p>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      {/* Coffee collection */}
      <section
        id="our-coffee"
        className="mx-auto max-w-6xl scroll-mt-20 px-4 py-14 sm:px-6 sm:py-20 lg:px-8"
      >
        <div className="max-w-2xl">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-coffee">
            OUR COLLECTION
          </p>
          <h2 className="font-display mt-2 text-2xl font-semibold tracking-tight text-espresso sm:text-3xl">
            Find your favourite brew
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-ink-muted sm:text-base">
            Three distinct ways to enjoy Daily Brew at home—ready-to-pour cold
            brew, whole roasted beans, and smooth instant coffee.
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {COFFEE_PRODUCTS.map((product) => (
            <article
              key={product.id}
              className="surface-card flex flex-col overflow-hidden"
            >
              <div className="aspect-[4/3] w-full overflow-hidden border-b border-border bg-cream-muted">
                <img
                  src={product.image}
                  alt={product.alt}
                  className="h-full w-full object-cover"
                />
              </div>

              <div className="flex flex-1 flex-col justify-between p-5 sm:p-6">
                <div>
                  <div className="flex items-baseline justify-between gap-2">
                    <h3 className="font-display text-lg font-semibold text-espresso">
                      {product.name}
                    </h3>
                    <span className="shrink-0 rounded-sm bg-cream-muted px-2 py-0.5 text-xs font-medium text-ink-muted">
                      {product.quantity}
                    </span>
                  </div>

                  <p className="mt-3 text-sm leading-relaxed text-ink-muted">
                    {product.description}
                  </p>
                </div>

                <div className="mt-5 flex items-baseline gap-2.5 border-t border-border pt-4">
                  <span className="text-lg font-semibold text-espresso">
                    {formatCurrencyINR(product.price)}
                  </span>
                  {product.mrp && (
                    <span className="text-xs text-ink-muted line-through">
                      MRP {formatCurrencyINR(product.mrp)}
                    </span>
                  )}
                </div>
              </div>
            </article>
          ))}
        </div>
      </section>

      {/* Brew Buddy promotional section */}
      <section className="bg-espresso text-cream">
        <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20 lg:px-8">
          <div className="grid items-center gap-10 lg:grid-cols-12 lg:gap-12">
            <div className="space-y-6 lg:col-span-6">
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-latte">
                AI COFFEE ASSISTANT
              </p>
              <h2 className="font-display text-2xl font-semibold tracking-tight text-cream sm:text-3xl">
                Meet Brew Buddy
              </h2>
              <p className="text-sm leading-relaxed text-latte/90 sm:text-base">
                Need help dialing in your cold brew or checking how to store your
                beans? Brew Buddy answers everyday questions using Daily Brew’s
                knowledge base.
              </p>

              <ul className="grid gap-3 sm:grid-cols-2">
                {BREW_BUDDY_CAPABILITIES.map((capability) => (
                  <li
                    key={capability}
                    className="flex items-center gap-2.5 text-sm text-cream"
                  >
                    <CheckCircle2
                      className="h-4 w-4 shrink-0 text-latte"
                      aria-hidden="true"
                    />
                    <span>{capability}</span>
                  </li>
                ))}
              </ul>

              <div className="pt-2">
                <Link
                  to="/brew-buddy"
                  className="btn-base border border-latte bg-cream px-5 py-2.5 text-espresso hover:bg-latte"
                >
                  <MessageSquare className="h-4 w-4" aria-hidden="true" />
                  <span>Start a conversation</span>
                </Link>
              </div>
            </div>

            <div className="lg:col-span-6">
              <div
                aria-label="Illustrative Brew Buddy conversation preview"
                className="rounded-xl border border-latte/25 bg-espresso-deep p-5 shadow-elevated sm:p-6"
              >
                <div className="flex items-center justify-between border-b border-latte/20 pb-3">
                  <div className="flex items-center gap-2">
                    <span className="flex h-7 w-7 items-center justify-center rounded-full bg-coffee text-cream">
                      <Coffee className="h-3.5 w-3.5" aria-hidden="true" />
                    </span>
                    <span className="text-sm font-semibold text-cream">
                      Brew Buddy
                    </span>
                  </div>
                  <span className="rounded-sm border border-latte/30 bg-espresso px-2 py-0.5 text-[11px] font-medium uppercase tracking-wider text-latte">
                    Illustrative preview
                  </span>
                </div>

                <div className="mt-4 space-y-3.5 text-sm">
                  <div className="ml-auto max-w-[85%] rounded-lg bg-coffee px-4 py-2.5 text-cream">
                    How long does cold brew last after opening?
                  </div>
                  <div className="mr-auto max-w-[90%] rounded-lg border border-latte/20 bg-espresso px-4 py-3 leading-relaxed text-cream/95">
                    Keep Daily Brew cold brew refrigerated at 2–6°C. Once
                    opened, finish it within 7 days.
                  </div>
                </div>

                <p className="mt-4 text-xs text-latte/75">
                  Static example from the Daily Brew knowledge base. Open Brew
                  Buddy for live Q&amp;A.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Unobtrusive backend health status */}
      <div className="mx-auto max-w-6xl px-4 pt-6 sm:px-6 lg:px-8">
        <div
          role="status"
          aria-live="polite"
          className="flex items-center justify-end gap-2 text-xs text-ink-muted"
        >
          <span
            className={`h-2 w-2 rounded-full ${
              healthState.loading
                ? 'bg-latte'
                : healthState.data
                  ? 'bg-forest'
                  : 'bg-red-600'
            }`}
            aria-hidden="true"
          />
          {healthState.loading && <span>Checking API connection...</span>}
          {!healthState.loading && healthState.data && (
            <span>
              API connected ({healthState.data.service}: {healthState.data.status})
            </span>
          )}
          {!healthState.loading && healthState.error && (
            <span>API unavailable ({healthState.error})</span>
          )}
        </div>
      </div>

      {/* Floating Brew Buddy button */}
      <Link
        to="/brew-buddy"
        aria-label="Open Brew Buddy assistant"
        className="fixed bottom-4 right-4 z-30 inline-flex items-center gap-2 rounded-full border border-latte/40 bg-espresso px-4 py-2.5 text-sm font-medium text-cream shadow-elevated transition-colors hover:bg-espresso-deep sm:bottom-6 sm:right-6"
      >
        <MessageSquare className="h-4 w-4 text-latte" aria-hidden="true" />
        <span>Brew Buddy</span>
      </Link>
    </div>
  )
}
