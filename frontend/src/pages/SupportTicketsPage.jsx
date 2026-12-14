import { RefreshCw } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import TicketDetailPanel from '../components/support/TicketDetailPanel'
import TicketList from '../components/support/TicketList'
import Button from '../components/ui/Button'
import ErrorBanner from '../components/ui/ErrorBanner'
import {
  getSupportSummary,
  getSupportTicket,
  getSupportTickets,
} from '../services/api'
import { formatNumber } from '../utils/formatters'

const PAGE_SIZE = 20
const VALID_STATUSES = ['open', 'closed', 'all']

const FILTER_TABS = [
  { value: 'open', label: 'Open' },
  { value: 'closed', label: 'Closed' },
  { value: 'all', label: 'All' },
]

export default function SupportTicketsPage() {
  const [searchParams, setSearchParams] = useSearchParams()

  const rawStatus = searchParams.get('status')
  const rawPage = searchParams.get('page')
  const selectedTicketId = (searchParams.get('ticket') || '').trim()

  const statusParam = rawStatus === null ? 'open' : rawStatus.trim().toLowerCase()
  const isStatusValid = VALID_STATUSES.includes(statusParam)

  const parsedPage = rawPage === null ? 1 : Number(rawPage)
  const isPageValid =
    rawPage === null ||
    (Number.isInteger(parsedPage) && parsedPage >= 1 && String(parsedPage) === rawPage.trim())

  const hasInvalidUrlParams = !isStatusValid || !isPageValid
  const activeStatus = isStatusValid ? statusParam : 'open'
  const activePage = isPageValid ? parsedPage : 1

  // Summary counts state
  const [summaryCounts, setSummaryCounts] = useState(null)

  // Ticket list state
  const [listState, setListState] = useState({
    loading: !hasInvalidUrlParams,
    refreshing: false,
    error: null,
    data: null,
  })

  // Ticket detail state
  const [detailState, setDetailState] = useState({
    loading: false,
    error: null,
    notFound: false,
    ticket: null,
  })

  // Per-ticket draft state (preserved across ticket switches & refreshes)
  const [draftsByTicketId, setDraftsByTicketId] = useState({})

  const [refreshNonce, setRefreshNonce] = useState(0)

  const summaryAbortRef = useRef(null)
  const summaryEpochRef = useRef(0)
  const listAbortRef = useRef(null)
  const listEpochRef = useRef(0)
  const detailAbortRef = useRef(null)
  const detailEpochRef = useRef(0)

  // Fetch summary counts for Open / Closed / All badges
  useEffect(() => {
    summaryAbortRef.current?.abort()
    const controller = new AbortController()
    summaryAbortRef.current = controller
    const epoch = (summaryEpochRef.current += 1)

    async function loadSummary() {
      try {
        const data = await getSupportSummary(controller.signal)
        if (summaryEpochRef.current !== epoch) return
        setSummaryCounts({
          total: data.total_tickets,
          open: data.open_tickets,
          closed: data.closed_tickets,
        })
      } catch (err) {
        if (err?.name === 'AbortError') return
      }
    }

    loadSummary()
    return () => {
      controller.abort()
    }
  }, [refreshNonce])

  // Fetch paginated ticket list
  useEffect(() => {
    if (hasInvalidUrlParams) {
      listAbortRef.current?.abort()
      return
    }

    listAbortRef.current?.abort()
    const controller = new AbortController()
    listAbortRef.current = controller
    const epoch = (listEpochRef.current += 1)

    async function loadList() {
      try {
        const data = await getSupportTickets(
          activeStatus,
          activePage,
          PAGE_SIZE,
          controller.signal,
        )
        if (listEpochRef.current !== epoch) return
        setListState({
          loading: false,
          refreshing: false,
          error: null,
          data,
        })
      } catch (err) {
        if (err?.name === 'AbortError') return
        if (listEpochRef.current !== epoch) return
        setListState((prev) => ({
          ...prev,
          loading: false,
          refreshing: false,
          error: err?.message || 'Unable to load support tickets.',
        }))
      }
    }

    loadList()
    return () => {
      controller.abort()
    }
  }, [activeStatus, activePage, hasInvalidUrlParams, refreshNonce])

  // Fetch selected ticket detail
  useEffect(() => {
    if (hasInvalidUrlParams || !selectedTicketId) {
      detailAbortRef.current?.abort()
      return
    }

    detailAbortRef.current?.abort()
    const controller = new AbortController()
    detailAbortRef.current = controller
    const epoch = (detailEpochRef.current += 1)

    async function loadDetail() {
      try {
        const ticket = await getSupportTicket(selectedTicketId, controller.signal)
        if (detailEpochRef.current !== epoch) return
        setDetailState({
          loading: false,
          error: null,
          notFound: false,
          ticket,
        })
      } catch (err) {
        if (err?.name === 'AbortError') return
        if (detailEpochRef.current !== epoch) return

        if (err?.status === 404) {
          setDetailState({
            loading: false,
            error: null,
            notFound: true,
            ticket: null,
          })
          return
        }

        setDetailState({
          loading: false,
          error: err?.message || 'Unable to load ticket details.',
          notFound: false,
          ticket: null,
        })
      }
    }

    loadDetail()
    return () => {
      controller.abort()
    }
  }, [selectedTicketId, hasInvalidUrlParams, refreshNonce])

  const handleStatusChange = useCallback(
    (nextStatus) => {
      setListState((prev) => ({ ...prev, loading: true, error: null }))
      setDetailState({ loading: false, error: null, notFound: false, ticket: null })
      setSearchParams({ status: nextStatus, page: '1' })
    },
    [setSearchParams],
  )

  const handlePageChange = useCallback(
    (nextPage) => {
      setListState((prev) => ({ ...prev, loading: true, error: null }))
      const nextParams = { status: activeStatus, page: String(nextPage) }
      if (selectedTicketId) nextParams.ticket = selectedTicketId
      setSearchParams(nextParams)
    },
    [activeStatus, selectedTicketId, setSearchParams],
  )

  const handleSelectTicket = useCallback(
    (ticketId) => {
      if (ticketId !== selectedTicketId) {
        setDetailState((prev) => ({
          ...prev,
          loading: true,
          error: null,
          notFound: false,
        }))
      }
      setSearchParams({
        status: activeStatus,
        page: String(activePage),
        ticket: ticketId,
      })
    },
    [activeStatus, activePage, selectedTicketId, setSearchParams],
  )

  const handleBackToList = useCallback(() => {
    setSearchParams({
      status: activeStatus,
      page: String(activePage),
    })
  }, [activeStatus, activePage, setSearchParams])

  const handleRefresh = useCallback(() => {
    setListState((prev) => ({
      ...prev,
      refreshing: Boolean(prev.data),
      loading: !prev.data,
      error: null,
    }))
    if (selectedTicketId) {
      setDetailState((prev) => ({
        ...prev,
        loading: !prev.ticket,
        error: null,
      }))
    }
    setRefreshNonce((n) => n + 1)
  }, [selectedTicketId])

  const handleResetFilters = useCallback(() => {
    setListState((prev) => ({ ...prev, loading: true, error: null }))
    setSearchParams({ status: 'open', page: '1' })
  }, [setSearchParams])

  const handleDraftChange = useCallback((ticketId, value) => {
    setDraftsByTicketId((prev) => ({
      ...prev,
      [ticketId]: value,
    }))
  }, [])

  const handleResetDraft = useCallback((ticketId) => {
    setDraftsByTicketId((prev) => {
      const next = { ...prev }
      delete next[ticketId]
      return next
    })
  }, [])

  const tickets = listState.data?.tickets ?? []
  const totalTickets = listState.data?.total_tickets ?? 0
  const totalPages = listState.data?.total_pages ?? 1

  const countForTab = (tabValue) => {
    if (!summaryCounts) return null
    if (tabValue === 'open') return summaryCounts.open
    if (tabValue === 'closed') return summaryCounts.closed
    return summaryCounts.total
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight text-espresso">
            Support tickets
          </h2>
          <p className="mt-1 text-sm text-ink-muted">
            Review customer issues and prepare helpful responses.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {summaryCounts && (
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="rounded-md border border-border bg-surface px-2.5 py-1 text-ink-muted">
                Total:{' '}
                <strong className="font-semibold text-espresso">
                  {formatNumber(summaryCounts.total)}
                </strong>
              </span>
              <span className="rounded-md border border-border bg-surface px-2.5 py-1 text-ink-muted">
                Open:{' '}
                <strong className="font-semibold text-espresso">
                  {formatNumber(summaryCounts.open)}
                </strong>
              </span>
              <span className="rounded-md border border-border bg-surface px-2.5 py-1 text-ink-muted">
                Closed:{' '}
                <strong className="font-semibold text-espresso">
                  {formatNumber(summaryCounts.closed)}
                </strong>
              </span>
            </div>
          )}

          <Button
            variant="outline"
            size="sm"
            loading={listState.refreshing}
            disabled={listState.loading || listState.refreshing}
            onClick={handleRefresh}
          >
            {!listState.refreshing && (
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            <span>Refresh</span>
          </Button>
        </div>
      </div>

      {/* Invalid URL parameter guard */}
      {hasInvalidUrlParams ? (
        <ErrorBanner
          title="Invalid ticket filter parameters"
          message="The URL contains an unsupported ticket status or page number."
          onRetry={handleResetFilters}
          retryLabel="Reset to Open tickets"
        />
      ) : (
        <>
          {/* Status filter tabs */}
          <div
            role="tablist"
            aria-label="Filter tickets by status"
            className="inline-flex flex-wrap gap-1 rounded-lg border border-border bg-surface p-1 shadow-card"
          >
            {FILTER_TABS.map((tab) => {
              const isActive = activeStatus === tab.value
              const tabCount = countForTab(tab.value)
              return (
                <button
                  key={tab.value}
                  type="button"
                  role="tab"
                  aria-selected={isActive}
                  onClick={() => handleStatusChange(tab.value)}
                  className={`inline-flex min-h-9 items-center gap-2 rounded-md px-3.5 py-1.5 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-espresso text-cream'
                      : 'text-ink-muted hover:bg-cream-muted hover:text-espresso'
                  }`}
                >
                  <span>{tab.label}</span>
                  {tabCount !== null && (
                    <span
                      className={`rounded-sm px-1.5 py-0.5 font-mono text-xs ${
                        isActive
                          ? 'bg-coffee text-cream'
                          : 'bg-cream-muted text-ink-muted'
                      }`}
                    >
                      {formatNumber(tabCount)}
                    </span>
                  )}
                </button>
              )
            })}
          </div>

          {/* Responsive split-pane (desktop) / list-to-detail (mobile) */}
          <div className="grid gap-6 lg:grid-cols-12 lg:items-start">
            <div
              className={`lg:col-span-5 ${
                selectedTicketId ? 'hidden lg:block' : 'block'
              }`}
            >
              <TicketList
                tickets={tickets}
                totalTickets={totalTickets}
                page={activePage}
                totalPages={totalPages}
                selectedTicketId={selectedTicketId}
                loading={listState.loading}
                refreshing={listState.refreshing}
                error={listState.error}
                onSelectTicket={handleSelectTicket}
                onPageChange={handlePageChange}
                onRetry={handleRefresh}
              />
            </div>

            <div
              className={`lg:col-span-7 ${
                selectedTicketId ? 'block' : 'hidden lg:block'
              }`}
            >
              <TicketDetailPanel
                ticketId={selectedTicketId}
                ticket={detailState.ticket}
                loading={detailState.loading}
                error={detailState.error}
                notFound={detailState.notFound}
                draftText={
                  selectedTicketId
                    ? draftsByTicketId[selectedTicketId]
                    : undefined
                }
                onDraftChange={(value) => {
                  if (selectedTicketId) {
                    handleDraftChange(selectedTicketId, value)
                  }
                }}
                onResetDraft={() => {
                  if (selectedTicketId) {
                    handleResetDraft(selectedTicketId)
                  }
                }}
                onBackToList={handleBackToList}
                onRetry={handleRefresh}
              />
            </div>
          </div>
        </>
      )}
    </div>
  )
}
