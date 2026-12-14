import { Check, ChevronDown, ChevronUp, Copy } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { formatNumber } from '../../utils/formatters'

export default function ResponseDetails({ meta, messageText }) {
  const [expanded, setExpanded] = useState(false)
  const [copyStatus, setCopyStatus] = useState('idle')
  const timerRef = useRef(null)

  useEffect(() => {
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [])

  async function handleCopy() {
    if (timerRef.current) clearTimeout(timerRef.current)
    try {
      if (!navigator?.clipboard?.writeText) {
        throw new Error('Clipboard unavailable')
      }
      await navigator.clipboard.writeText(messageText ?? '')
      setCopyStatus('copied')
    } catch {
      setCopyStatus('failed')
    }
    timerRef.current = setTimeout(() => setCopyStatus('idle'), 2000)
  }

  const latencyText =
    meta && typeof meta.latency_s === 'number' && Number.isFinite(meta.latency_s)
      ? `${meta.latency_s.toFixed(2)} s`
      : null

  return (
    <div className="mt-2 text-xs text-ink-muted">
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={handleCopy}
          aria-label={
            copyStatus === 'copied'
              ? 'Copied'
              : copyStatus === 'failed'
                ? 'Copy failed'
                : 'Copy response'
          }
          title="Copy response"
          className="inline-flex items-center gap-1 rounded px-1.5 py-1 text-xs text-ink-muted transition-colors hover:bg-cream-muted hover:text-espresso"
        >
          {copyStatus === 'copied' ? (
            <>
              <Check className="h-3.5 w-3.5 text-forest-dark" aria-hidden="true" />
              <span className="text-forest-dark">Copied</span>
            </>
          ) : (
            <>
              <Copy className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="sr-only">Copy</span>
            </>
          )}
        </button>

        {meta && (
          <>
            <button
              type="button"
              onClick={() => setExpanded((prev) => !prev)}
              aria-expanded={expanded}
              className="inline-flex items-center gap-1 rounded px-1.5 py-1 text-xs text-ink-muted transition-colors hover:bg-cream-muted hover:text-espresso"
            >
              <span>Response details</span>
              {expanded ? (
                <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
              ) : (
                <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
              )}
            </button>

            {latencyText && (
              <span className="font-mono text-[11px] text-ink-muted/80">
                {latencyText}
              </span>
            )}
          </>
        )}

        <span className="sr-only" aria-live="polite">
          {copyStatus === 'copied'
            ? 'Copied to clipboard'
            : copyStatus === 'failed'
              ? 'Copy failed'
              : ''}
        </span>
      </div>

      {expanded && meta && (
        <dl className="mt-1.5 grid grid-cols-2 gap-x-3 gap-y-1.5 rounded-lg border border-border bg-surface p-2.5 sm:grid-cols-3">
          <div>
            <dt className="text-[11px] uppercase tracking-wide text-ink-muted">
              Input tokens
            </dt>
            <dd className="mt-0.5 font-mono text-xs font-medium text-ink">
              {formatNumber(meta.input_tokens)}
            </dd>
          </div>

          <div>
            <dt className="text-[11px] uppercase tracking-wide text-ink-muted">
              Output tokens
            </dt>
            <dd className="mt-0.5 font-mono text-xs font-medium text-ink">
              {formatNumber(meta.output_tokens)}
            </dd>
          </div>

          <div>
            <dt className="text-[11px] uppercase tracking-wide text-ink-muted">
              Route
            </dt>
            <dd className="mt-0.5 font-mono text-xs font-medium text-ink">
              {meta.route || '—'}
            </dd>
          </div>

          <div>
            <dt className="text-[11px] uppercase tracking-wide text-ink-muted">
              Cache hit
            </dt>
            <dd className="mt-0.5 font-medium text-ink">
              {meta.cache_hit ? 'Yes' : 'No'}
            </dd>
          </div>

          <div>
            <dt className="text-[11px] uppercase tracking-wide text-ink-muted">
              Latency
            </dt>
            <dd className="mt-0.5 font-mono text-xs font-medium text-ink">
              {latencyText || '—'}
            </dd>
          </div>

          <div className="col-span-2 sm:col-span-3">
            <dt className="text-[11px] uppercase tracking-wide text-ink-muted">
              Retrieved KB IDs
            </dt>
            <dd className="mt-0.5 font-mono text-xs text-ink">
              {Array.isArray(meta.retrieved_ids) &&
              meta.retrieved_ids.length > 0
                ? meta.retrieved_ids.join(', ')
                : 'None'}
            </dd>
          </div>
        </dl>
      )}
    </div>
  )
}
