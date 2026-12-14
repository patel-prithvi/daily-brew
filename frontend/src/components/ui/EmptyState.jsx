export default function EmptyState({
  icon: Icon,
  heading,
  description,
  action,
  className = '',
}) {
  return (
    <div
      className={`surface-card flex flex-col items-center justify-center px-4 py-10 text-center sm:px-6 ${className}`.trim()}
    >
      {Icon && (
        <div
          className="mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-cream-muted text-espresso"
          aria-hidden="true"
        >
          <Icon className="h-5 w-5" />
        </div>
      )}
      {heading && (
        <h3 className="text-base font-semibold text-espresso">{heading}</h3>
      )}
      {description && (
        <p className="mt-1 max-w-md text-sm text-ink-muted">{description}</p>
      )}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}
