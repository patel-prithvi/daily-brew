export default function KpiCard({
  label,
  value,
  icon: Icon,
  description,
  className = '',
}) {
  return (
    <div className={`surface-card p-4 sm:p-5 ${className}`.trim()}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-xs font-medium uppercase tracking-wide text-ink-muted">
            {label}
          </p>
          <p className="mt-1.5 truncate text-2xl font-semibold tracking-tight text-espresso">
            {value ?? '—'}
          </p>
          {description && (
            <p className="mt-1 text-xs text-ink-muted">{description}</p>
          )}
        </div>
        {Icon && (
          <div
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-cream-muted text-espresso"
            aria-hidden="true"
          >
            <Icon className="h-4 w-4" />
          </div>
        )}
      </div>
    </div>
  )
}
