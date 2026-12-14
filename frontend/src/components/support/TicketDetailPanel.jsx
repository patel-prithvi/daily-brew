import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Info,
  MessageSquareText,
  Package,
  RotateCcw,
  User,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import Button from '../ui/Button'
import CopyButton from '../ui/CopyButton'
import EmptyState from '../ui/EmptyState'
import ErrorBanner from '../ui/ErrorBanner'
import LoadingSkeleton from '../ui/LoadingSkeleton'
import StatusBadge from '../ui/StatusBadge'
import ChannelBadge from './ChannelBadge'
import {
  formatCurrencyINR,
  formatNumber,
  formatTimestampIST,
} from '../../utils/formatters'

export default function TicketDetailPanel({
  ticketId,
  ticket,
  loading,
  error,
  notFound,
  draftText,
  onDraftChange,
  onResetDraft,
  onBackToList,
  onRetry,
}) {
  if (!ticketId) {
    return (
      <EmptyState
        icon={MessageSquareText}
        heading="Select a support ticket"
        description="Choose a ticket from the list to inspect customer details, latest order status, and prepare a suggested reply."
      />
    )
  }

  return (
    <div className="space-y-4">
      {/* Mobile back navigation */}
      <div className="lg:hidden">
        <Button variant="outline" size="sm" onClick={onBackToList}>
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>Back to tickets</span>
        </Button>
      </div>

      {loading && (
        <div className="surface-card space-y-4 p-5 sm:p-6">
          <LoadingSkeleton variant="card" />
          <LoadingSkeleton lines={5} />
        </div>
      )}

      {!loading && error && (
        <ErrorBanner
          title="Unable to load ticket details"
          message={error}
          onRetry={onRetry}
          retryLabel="Retry"
        />
      )}

      {!loading && !error && notFound && (
        <EmptyState
          icon={MessageSquareText}
          heading="Ticket not found"
          description={`No support ticket with ID "${ticketId}" was found.`}
        />
      )}

      {!loading && !error && !notFound && ticket && (
        <div className="space-y-5">
          {/* Ticket header & original message */}
          <section
            aria-label="Ticket details"
            className="surface-card space-y-5 p-5 sm:p-6"
          >
            <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border pb-4">
              <div>
                <div className="flex flex-wrap items-center gap-2.5">
                  <h3 className="font-mono text-lg font-semibold text-espresso">
                    {ticket.ticket_id}
                  </h3>
                  <StatusBadge status={ticket.status} />
                  <ChannelBadge
                    channel={ticket.channel}
                    className="rounded-sm border border-border bg-cream px-2 py-0.5 font-medium"
                  />
                </div>
                <p className="mt-1 text-xs text-ink-muted">
                  Created {formatTimestampIST(ticket.created_at)}
                </p>
              </div>

              <div className="flex items-center gap-2.5">
                <div
                  className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-cream-muted text-espresso"
                  aria-hidden="true"
                >
                  <User className="h-4 w-4" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-espresso">
                    {ticket.customer_name || 'Unknown customer'}
                  </p>
                  <p className="font-mono text-xs text-ink-muted">
                    {ticket.customer_phone}
                  </p>
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-muted">
              <span>
                Customer open tickets:{' '}
                <strong className="font-semibold text-espresso">
                  {formatNumber(ticket.open_ticket_count)}
                </strong>
              </span>
            </div>

            {ticket.has_multiple_open_tickets && (
              <div
                role="status"
                className="flex items-start gap-2.5 rounded-lg border border-amber-300 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-950 sm:text-sm"
              >
                <AlertTriangle
                  className="mt-0.5 h-4 w-4 shrink-0 text-amber-800"
                  aria-hidden="true"
                />
                <span>
                  This customer has {formatNumber(ticket.open_ticket_count)} open
                  tickets.
                </span>
              </div>
            )}

            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-ink-muted">
                Customer message
              </p>
              <div className="mt-2 rounded-lg border border-border bg-cream/60 p-4 text-sm leading-relaxed text-ink">
                <p className="whitespace-pre-wrap break-words">
                  {ticket.message}
                </p>
              </div>
            </div>
          </section>

          {/* Latest customer order */}
          <section
            aria-label="Latest customer order"
            className="surface-card space-y-4 p-5 sm:p-6"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h4 className="text-base font-semibold text-espresso">
                  Latest customer order
                </h4>
                <p className="mt-0.5 flex items-start gap-1.5 text-xs text-ink-muted">
                  <Info
                    className="mt-0.5 h-3.5 w-3.5 shrink-0 text-coffee"
                    aria-hidden="true"
                  />
                  <span>
                    This is the customer&apos;s most recent order on file, not
                    necessarily the order associated with this complaint.
                  </span>
                </p>
              </div>

              <Link
                to={`/support/orders?q=${encodeURIComponent(ticket.customer_phone)}`}
                className="inline-flex shrink-0 items-center gap-1 text-xs font-medium text-espresso hover:text-coffee sm:text-sm"
              >
                <span>View all customer orders</span>
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </div>

            {!ticket.latest_order ? (
              <div className="rounded-lg border border-border bg-cream/50 p-4 text-sm text-ink-muted">
                No orders found for this customer.
              </div>
            ) : (
              <div className="space-y-3 rounded-lg border border-border bg-cream/40 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Package
                      className="h-4 w-4 text-coffee"
                      aria-hidden="true"
                    />
                    <span className="font-mono text-sm font-semibold text-espresso">
                      {ticket.latest_order.order_id}
                    </span>
                    <StatusBadge status={ticket.latest_order.status} />
                  </div>

                  {ticket.latest_order.is_delayed && (
                    <span className="inline-flex items-center gap-1 rounded-sm border border-red-200 bg-red-50 px-2 py-0.5 text-xs font-medium text-red-800">
                      <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                      <span>Delayed shipment</span>
                    </span>
                  )}
                </div>

                <p className="break-words text-sm text-ink">
                  {ticket.latest_order.items || '—'}
                </p>

                <dl className="grid grid-cols-2 gap-3 border-t border-border pt-3 text-xs sm:grid-cols-3">
                  <div>
                    <dt className="text-ink-muted">Total amount</dt>
                    <dd className="mt-0.5 font-semibold text-espresso">
                      {formatCurrencyINR(ticket.latest_order.total)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Created</dt>
                    <dd className="mt-0.5 text-ink">
                      {formatTimestampIST(ticket.latest_order.created_at)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Pincode</dt>
                    <dd className="mt-0.5 font-mono text-ink">
                      {ticket.latest_order.pincode || '—'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Courier</dt>
                    <dd className="mt-0.5 text-ink">
                      {ticket.latest_order.courier || '—'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">AWB</dt>
                    <dd className="mt-0.5 font-mono text-ink">
                      {ticket.latest_order.awb || '—'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Shipped</dt>
                    <dd className="mt-0.5 text-ink">
                      {ticket.latest_order.shipped_at
                        ? formatTimestampIST(ticket.latest_order.shipped_at)
                        : 'Not shipped'}
                    </dd>
                  </div>
                </dl>
              </div>
            )}
          </section>

          {/* Editable suggested reply */}
          <section
            aria-label="Suggested reply"
            className="surface-card space-y-3 p-5 sm:p-6"
          >
            {(() => {
              const originalReply = ticket.suggested_reply || ''
              const currentDraft = draftText ?? originalReply
              const isEdited = currentDraft !== originalReply
              const hasCopyableText = Boolean(currentDraft.trim())

              return (
                <>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <h4 className="text-base font-semibold text-espresso">
                          Suggested reply
                        </h4>
                        {isEdited && (
                          <span className="rounded-sm border border-coffee/30 bg-coffee/10 px-2 py-0.5 text-xs font-medium text-coffee-dark">
                            Edited
                          </span>
                        )}
                      </div>
                      <p className="mt-0.5 text-xs text-ink-muted">
                        Review and edit before sharing with the customer.
                      </p>
                    </div>
                  </div>

                  <div>
                    <label
                      htmlFor={`suggested-reply-${ticket.ticket_id}`}
                      className="sr-only"
                    >
                      Editable suggested reply
                    </label>
                    <textarea
                      id={`suggested-reply-${ticket.ticket_id}`}
                      rows={5}
                      value={currentDraft}
                      onChange={(e) => onDraftChange?.(e.target.value)}
                      className="input-base min-h-[120px] resize-y leading-relaxed"
                    />
                    {!hasCopyableText && (
                      <p className="mt-1 text-xs text-ink-muted">
                        Enter reply text to enable copying.
                      </p>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <CopyButton
                        text={hasCopyableText ? currentDraft : ''}
                        label="Copy reply"
                        copiedLabel="Copied"
                        failedLabel="Copy failed"
                        variant="primary"
                        size="sm"
                      />

                      <Button
                        variant="outline"
                        size="sm"
                        disabled={!isEdited}
                        onClick={onResetDraft}
                      >
                        <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>Reset reply</span>
                      </Button>
                    </div>
                  </div>

                  <p className="border-t border-border pt-3 text-xs text-ink-muted">
                    Suggested replies are generated using deterministic
                    status-based templates and require human review. No messages
                    are sent or saved to the database.
                  </p>
                </>
              )
            })()}
          </section>
        </div>
      )}
    </div>
  )
}
