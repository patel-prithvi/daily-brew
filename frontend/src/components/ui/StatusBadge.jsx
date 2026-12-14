import { formatStatusLabel } from '../../utils/formatters'

const STATUS_STYLES = {
  delivered: 'bg-forest/10 text-forest-dark border-forest/25',
  closed: 'bg-forest/10 text-forest-dark border-forest/25',
  shipped: 'bg-coffee/10 text-coffee-dark border-coffee/25',
  packed: 'bg-latte/45 text-espresso border-latte',
  open: 'bg-latte/45 text-espresso border-latte',
  returned: 'bg-red-50 text-red-800 border-red-200',
  delayed: 'bg-red-50 text-red-800 border-red-200',
}

export default function StatusBadge({ status, label, className = '' }) {
  const key = typeof status === 'string' ? status.trim().toLowerCase() : ''
  const styleClass =
    STATUS_STYLES[key] || 'bg-cream-muted text-ink-muted border-border'
  const displayLabel = label ?? formatStatusLabel(status)

  return (
    <span
      className={`inline-flex items-center rounded-sm border px-2 py-0.5 text-xs font-medium leading-4 ${styleClass} ${className}`.trim()}
    >
      {displayLabel}
    </span>
  )
}
