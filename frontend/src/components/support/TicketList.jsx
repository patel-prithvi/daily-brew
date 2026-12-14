import { AlertTriangle, MessageSquareText } from 'lucide-react'
import EmptyState from '../ui/EmptyState'
import ErrorBanner from '../ui/ErrorBanner'
import LoadingSkeleton from '../ui/LoadingSkeleton'
import Pagination from '../ui/Pagination'
import StatusBadge from '../ui/StatusBadge'
import ChannelBadge from './ChannelBadge'
import { formatTimestampIST } from '../../utils/formatters'

export default function TicketList({
  tickets,
  totalTickets,
  page,
  totalPages,
  selectedTicketId,
  loading,
  refreshing,
  error,
  onSelectTicket,
  onPageChange,
  onRetry,
}) {
  if (loading && !tickets.length) {
    return (
      <div className="surface-card space-y-3 p-4">
        {Array.from({ length: 5 }, (_, index) => (
          <LoadingSkeleton key={index} lines={3} />
        ))}
      </div>
    )
  }

  if (error) {
    return (
      <ErrorBanner
        title="Unable to load support tickets"
        message={error}
        onRetry={onRetry}
        retryLabel="Retry"
      />
    )
  }

  if (!tickets.length) {
    return (
      <EmptyState
        icon={MessageSquareText}
        heading="No tickets found"
        description="There are no support tickets matching the selected filter and page."
      />
    )
  }

  return (
    <div className="surface-card flex flex-col overflow-hidden">
      <div className="flex items-center justify-between border-b border-border bg-cream/60 px-4 py-3 text-xs text-ink-muted">
        <span>
          Showing {tickets.length} of {totalTickets} tickets
        </span>
        {loading && <span>Loading page {page}...</span>}
      </div>

      <div
        role="listbox"
        aria-label="Support ticket list"
        className="divide-y divide-border"
      >
        {tickets.map((ticket) => {
          const isSelected = ticket.ticket_id === selectedTicketId

          return (
            <button
              key={ticket.ticket_id}
              type="button"
              role="option"
              aria-selected={isSelected}
              onClick={() => onSelectTicket?.(ticket.ticket_id)}
              className={`w-full cursor-pointer px-4 py-3.5 text-left transition-colors ${
                isSelected
                  ? 'border-l-4 border-l-espresso bg-cream-muted/80'
                  : 'hover:bg-cream/60'
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-semibold text-espresso">
                    {ticket.ticket_id}
                  </span>
                  <StatusBadge status={ticket.status} />
                </div>

                <ChannelBadge channel={ticket.channel} />
              </div>

              <div className="mt-1.5 flex flex-wrap items-baseline justify-between gap-2">
                <p className="text-sm font-semibold text-ink">
                  {ticket.customer_name || 'Unknown customer'}
                </p>
                <span className="font-mono text-xs text-ink-muted">
                  {ticket.customer_phone}
                </span>
              </div>

              <p className="mt-1.5 line-clamp-2 break-words text-xs leading-relaxed text-ink-muted">
                {ticket.message}
              </p>

              <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-ink-muted">
                <span>{formatTimestampIST(ticket.created_at)}</span>

                {ticket.has_multiple_open_tickets && (
                  <span className="inline-flex items-center gap-1 rounded-sm border border-amber-300 bg-amber-50 px-1.5 py-0.5 font-medium text-amber-900">
                    <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                    <span>{ticket.open_ticket_count} open tickets</span>
                  </span>
                )}
              </div>
            </button>
          )
        })}
      </div>

      <div className="border-t border-border bg-cream/40 px-4 py-3">
        <Pagination
          page={page}
          totalPages={totalPages}
          disabled={loading || refreshing}
          onPageChange={onPageChange}
        />
      </div>
    </div>
  )
}
