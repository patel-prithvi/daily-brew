export default function LoadingSkeleton({
  lines = 3,
  variant = 'block',
  className = '',
}) {
  const lineCount = Math.max(1, lines)

  if (variant === 'card') {
    return (
      <div
        role="status"
        aria-label="Loading content"
        className={`surface-card space-y-3 p-4 sm:p-5 ${className}`.trim()}
      >
        <div className="h-3 w-24 animate-pulse rounded-sm bg-latte/45" />
        <div className="h-7 w-32 animate-pulse rounded-sm bg-latte/55" />
        <div className="h-3 w-40 animate-pulse rounded-sm bg-latte/35" />
        <span className="sr-only">Loading...</span>
      </div>
    )
  }

  return (
    <div
      role="status"
      aria-label="Loading content"
      className={`space-y-2.5 ${className}`.trim()}
    >
      {Array.from({ length: lineCount }, (_, index) => (
        <div
          key={index}
          className={`h-4 animate-pulse rounded-sm bg-latte/45 ${
            index === lineCount - 1 && lineCount > 1 ? 'w-3/4' : 'w-full'
          }`}
        />
      ))}
      <span className="sr-only">Loading...</span>
    </div>
  )
}
