import { ChevronLeft, ChevronRight } from 'lucide-react'
import Button from './Button'

export default function Pagination({
  page = 1,
  totalPages = 1,
  onPageChange,
  disabled = false,
  className = '',
}) {
  const safeTotal = Math.max(0, Number(totalPages) || 0)
  const safePage = Math.max(1, Number(page) || 1)
  const canGoPrev = !disabled && safePage > 1
  const canGoNext = !disabled && safeTotal > 0 && safePage < safeTotal

  return (
    <nav
      aria-label="Pagination"
      className={`flex flex-wrap items-center justify-between gap-3 ${className}`.trim()}
    >
      <p className="text-sm text-ink-muted">
        Page <span className="font-medium text-ink">{safePage}</span> of{' '}
        <span className="font-medium text-ink">{Math.max(1, safeTotal)}</span>
      </p>

      <div className="flex items-center gap-2">
        <Button
          variant="outline"
          size="sm"
          disabled={!canGoPrev}
          onClick={() => onPageChange?.(safePage - 1)}
          aria-label="Previous page"
        >
          <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          <span>Previous</span>
        </Button>

        <Button
          variant="outline"
          size="sm"
          disabled={!canGoNext}
          onClick={() => onPageChange?.(safePage + 1)}
          aria-label="Next page"
        >
          <span>Next</span>
          <ChevronRight className="h-4 w-4" aria-hidden="true" />
        </Button>
      </div>
    </nav>
  )
}
