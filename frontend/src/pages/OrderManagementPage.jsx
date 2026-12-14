import { useCallback, useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import DelayedShipmentsPanel from '../components/support/DelayedShipmentsPanel'
import OrderLookupPanel from '../components/support/OrderLookupPanel'
import { getDelayedShipments, searchCustomerOrders } from '../services/api'

const PAGE_SIZE = 20
const MAX_QUERY_LENGTH = 64

export default function OrderManagementPage() {
  const [searchParams, setSearchParams] = useSearchParams()

  const viewParam = searchParams.get('view')
  const activeTab = viewParam === 'delayed' ? 'delayed' : 'lookup'
  const urlQuery = (searchParams.get('q') || '').trim()
  const rawPage = Number.parseInt(searchParams.get('page') || '1', 10)
  const delayedPage = Number.isFinite(rawPage) && rawPage >= 1 ? rawPage : 1

  // Lookup state
  const [lookupState, setLookupState] = useState({
    loading: false,
    error: null,
    notFound: false,
    result: null,
  })
  const [lookupNonce, setLookupNonce] = useState(0)
  const lookupAbortRef = useRef(null)
  const lookupEpochRef = useRef(0)

  // Delayed shipments state
  const [delayedState, setDelayedState] = useState({
    loading: false,
    refreshing: false,
    error: null,
    data: null,
  })
  const [delayedNonce, setDelayedNonce] = useState(0)
  const delayedAbortRef = useRef(null)
  const delayedEpochRef = useRef(0)

  // Sync customer search with URL ?q= when on lookup tab
  useEffect(() => {
    if (activeTab !== 'lookup') {
      lookupAbortRef.current?.abort()
      return
    }

    if (!urlQuery) {
      lookupAbortRef.current?.abort()
      lookupEpochRef.current += 1
      setLookupState({
        loading: false,
        error: null,
        notFound: false,
        result: null,
      })
      return
    }

    if (urlQuery.length > MAX_QUERY_LENGTH) {
      lookupAbortRef.current?.abort()
      lookupEpochRef.current += 1
      setLookupState({
        loading: false,
        error: `Search query must not exceed ${MAX_QUERY_LENGTH} characters.`,
        notFound: false,
        result: null,
      })
      return
    }

    lookupAbortRef.current?.abort()
    const controller = new AbortController()
    lookupAbortRef.current = controller
    const epoch = (lookupEpochRef.current += 1)

    setLookupState((prev) => ({
      ...prev,
      loading: true,
      error: null,
      notFound: false,
    }))

    async function runSearch() {
      try {
        const data = await searchCustomerOrders(urlQuery, controller.signal)
        if (lookupEpochRef.current !== epoch) return
        setLookupState({
          loading: false,
          error: null,
          notFound: false,
          result: data,
        })
      } catch (err) {
        if (err?.name === 'AbortError') return
        if (lookupEpochRef.current !== epoch) return

        if (err?.status === 404) {
          setLookupState({
            loading: false,
            error: null,
            notFound: true,
            result: null,
          })
          return
        }

        setLookupState({
          loading: false,
          error: err?.message || 'Unable to search customer orders.',
          notFound: false,
          result: null,
        })
      }
    }

    runSearch()
    return () => {
      controller.abort()
    }
  }, [activeTab, urlQuery, lookupNonce])

  // Sync delayed shipments with URL ?view=delayed&page=N
  useEffect(() => {
    if (activeTab !== 'delayed') {
      delayedAbortRef.current?.abort()
      return
    }

    delayedAbortRef.current?.abort()
    const controller = new AbortController()
    delayedAbortRef.current = controller
    const epoch = (delayedEpochRef.current += 1)

    setDelayedState((prev) => ({
      ...prev,
      loading: !prev.data,
      refreshing: Boolean(prev.data),
      error: null,
    }))

    async function loadDelayed() {
      try {
        const data = await getDelayedShipments(
          delayedPage,
          PAGE_SIZE,
          controller.signal,
        )
        if (delayedEpochRef.current !== epoch) return
        setDelayedState({
          loading: false,
          refreshing: false,
          error: null,
          data,
        })
      } catch (err) {
        if (err?.name === 'AbortError') return
        if (delayedEpochRef.current !== epoch) return
        setDelayedState((prev) => ({
          ...prev,
          loading: false,
          refreshing: false,
          error: err?.message || 'Unable to load delayed shipments.',
        }))
      }
    }

    loadDelayed()
    return () => {
      controller.abort()
    }
  }, [activeTab, delayedPage, delayedNonce])

  const handleTabChange = useCallback(
    (nextTab) => {
      if (nextTab === 'delayed') {
        setSearchParams({ view: 'delayed' })
      } else {
        setSearchParams({})
      }
    },
    [setSearchParams],
  )

  const handleSearch = useCallback(
    (query) => {
      setSearchParams({ q: query })
    },
    [setSearchParams],
  )

  const handleClearSearch = useCallback(() => {
    setSearchParams({})
  }, [setSearchParams])

  const handleDelayedPageChange = useCallback(
    (nextPage) => {
      setSearchParams({ view: 'delayed', page: String(nextPage) })
    },
    [setSearchParams],
  )

  const handleViewCustomerOrders = useCallback(
    (phone) => {
      setSearchParams({ q: phone })
    },
    [setSearchParams],
  )

  return (
    <div className="space-y-6">
      {/* Page heading */}
      <div>
        <h2 className="text-2xl font-semibold tracking-tight text-espresso">
          Order management
        </h2>
        <p className="mt-1 text-sm text-ink-muted">
          Find customer orders and monitor delayed shipments.
        </p>
      </div>

      {/* Tabs */}
      <div
        role="tablist"
        aria-label="Order management views"
        className="inline-flex flex-wrap gap-1 rounded-lg border border-border bg-surface p-1 shadow-card"
      >
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === 'lookup'}
          onClick={() => handleTabChange('lookup')}
          className={`min-h-9 rounded-md px-4 py-1.5 text-sm font-medium transition-colors ${
            activeTab === 'lookup'
              ? 'bg-espresso text-cream'
              : 'text-ink-muted hover:bg-cream-muted hover:text-espresso'
          }`}
        >
          Order lookup
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={activeTab === 'delayed'}
          onClick={() => handleTabChange('delayed')}
          className={`min-h-9 rounded-md px-4 py-1.5 text-sm font-medium transition-colors ${
            activeTab === 'delayed'
              ? 'bg-espresso text-cream'
              : 'text-ink-muted hover:bg-cream-muted hover:text-espresso'
          }`}
        >
          Delayed shipments
        </button>
      </div>

      {/* Active tab panel */}
      {activeTab === 'lookup' ? (
        <OrderLookupPanel
          key={urlQuery}
          activeQuery={urlQuery}
          loading={lookupState.loading}
          error={lookupState.error}
          notFound={lookupState.notFound}
          result={lookupState.result}
          onSearch={handleSearch}
          onClear={handleClearSearch}
          onRetry={() => setLookupNonce((n) => n + 1)}
        />
      ) : (
        <DelayedShipmentsPanel
          data={delayedState.data}
          loading={delayedState.loading}
          refreshing={delayedState.refreshing}
          error={delayedState.error}
          page={delayedPage}
          onPageChange={handleDelayedPageChange}
          onRefresh={() => setDelayedNonce((n) => n + 1)}
          onViewCustomerOrders={handleViewCustomerOrders}
        />
      )}
    </div>
  )
}
