import {
  CheckCircle2,
  Clock,
  Cpu,
  History,
  IndianRupee,
  RefreshCw,
  SlidersHorizontal,
} from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import AnalyticsCharts from '../components/analytics/AnalyticsCharts'
import OptimizationBreakdown from '../components/analytics/OptimizationBreakdown'
import PerQuestionEvaluation from '../components/analytics/PerQuestionEvaluation'
import Button from '../components/ui/Button'
import EmptyState from '../components/ui/EmptyState'
import ErrorBanner from '../components/ui/ErrorBanner'
import KpiCard from '../components/ui/KpiCard'
import LoadingSkeleton from '../components/ui/LoadingSkeleton'
import { getAnalytics } from '../services/api'
import {
  formatCurrencyINR,
  formatNumber,
  formatPercent,
} from '../utils/formatters'

function isValidAnalyticsPayload(data) {
  return (
    data &&
    typeof data === 'object' &&
    data.baseline &&
    data.optimized &&
    data.comparison &&
    data.route_distribution &&
    data.pricing_assumptions &&
    data.metadata &&
    Array.isArray(data.per_question)
  )
}

export default function AIPerformancePage() {
  const [analytics, setAnalytics] = useState(null)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState(null)

  const abortRef = useRef(null)
  const epochRef = useRef(0)

  const fetchAnalytics = useCallback(async ({ isRefresh = false } = {}) => {
    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller
    const epoch = (epochRef.current += 1)

    setError(null)
    if (isRefresh) {
      setRefreshing(true)
    } else {
      setLoading(true)
    }

    try {
      const data = await getAnalytics(controller.signal)
      if (epochRef.current !== epoch) return

      if (!isValidAnalyticsPayload(data)) {
        throw new Error('Received an invalid benchmark analytics response.')
      }

      setAnalytics(data)
    } catch (err) {
      if (err?.name === 'AbortError') return
      if (epochRef.current !== epoch) return
      setError(err?.message || 'Unable to load benchmark analytics.')
    } finally {
      if (epochRef.current === epoch) {
        setLoading(false)
        setRefreshing(false)
      }
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    abortRef.current = controller
    const epoch = (epochRef.current += 1)

    async function loadInitial() {
      try {
        const data = await getAnalytics(controller.signal)
        if (epochRef.current !== epoch) return

        if (!isValidAnalyticsPayload(data)) {
          throw new Error('Received an invalid benchmark analytics response.')
        }

        setAnalytics(data)
        setError(null)
      } catch (err) {
        if (err?.name === 'AbortError') return
        if (epochRef.current !== epoch) return
        setError(err?.message || 'Unable to load benchmark analytics.')
      } finally {
        if (epochRef.current === epoch) {
          setLoading(false)
        }
      }
    }

    loadInitial()
    return () => {
      controller.abort()
    }
  }, [])

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight text-espresso">
            AI performance
          </h2>
          <p className="mt-1 text-sm text-ink-muted">
            Brew Buddy — Baseline vs optimized
          </p>

          {analytics?.metadata && (
            <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
              <span className="inline-flex items-center gap-1.5 rounded-sm border border-coffee/25 bg-coffee/10 px-2.5 py-1 font-medium text-coffee-dark">
                <History className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Historical benchmark (not live telemetry)</span>
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-sm border border-border bg-surface px-2.5 py-1 font-mono text-ink-muted">
                <Cpu className="h-3.5 w-3.5 text-coffee" aria-hidden="true" />
                <span>{analytics.metadata.model}</span>
              </span>
              <span className="rounded-sm border border-border bg-surface px-2.5 py-1 text-ink-muted">
                {formatNumber(analytics.metadata.question_count)} evaluation
                questions
              </span>
            </div>
          )}
        </div>

        <Button
          variant="outline"
          size="sm"
          loading={refreshing}
          disabled={loading || refreshing}
          onClick={() => fetchAnalytics({ isRefresh: Boolean(analytics) })}
          className="self-start"
        >
          {!refreshing && (
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          )}
          <span>Refresh</span>
        </Button>
      </div>

      {/* Error state */}
      {error && (
        <ErrorBanner
          title="Unable to load AI performance analytics"
          message={error}
          onRetry={() => fetchAnalytics({ isRefresh: Boolean(analytics) })}
          retryLabel="Retry"
        />
      )}

      {/* Initial loading state */}
      {loading && !analytics && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {Array.from({ length: 4 }, (_, index) => (
              <LoadingSkeleton key={index} variant="card" />
            ))}
          </div>
          <div className="surface-card p-6">
            <LoadingSkeleton lines={6} />
          </div>
        </div>
      )}

      {/* Loaded content */}
      {analytics && (
        <>
          {/* Main KPI cards */}
          <section aria-label="Benchmark headline improvements">
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <KpiCard
                label="Estimated cost reduction"
                value={formatPercent(
                  analytics.comparison.estimated_cost_reduction_percentage,
                  { decimals: 2 },
                )}
                icon={IndianRupee}
                description={`${formatCurrencyINR(analytics.baseline.estimated_cost_per_1000_inr, { decimals: 2 })} → ${formatCurrencyINR(analytics.optimized.estimated_cost_per_1000_inr, { decimals: 2 })} / 1k`}
              />

              <KpiCard
                label="Input token reduction"
                value={formatPercent(
                  analytics.comparison.input_token_reduction_percentage,
                  { decimals: 2 },
                )}
                icon={SlidersHorizontal}
                description={`${formatNumber(analytics.baseline.total_input_tokens)} → ${formatNumber(analytics.optimized.total_input_tokens)} tokens`}
              />

              <KpiCard
                label="Average latency reduction"
                value={formatPercent(
                  analytics.comparison.average_latency_reduction_percentage,
                  { decimals: 2 },
                )}
                icon={Clock}
                description={`${analytics.baseline.average_latency_s.toFixed(2)} s → ${analytics.optimized.average_latency_s.toFixed(2)} s`}
              />

              <KpiCard
                label="Optimized answer quality"
                value={`${analytics.optimized.good_answers}/${analytics.optimized.question_count} (${formatPercent(analytics.optimized.quality_percentage, { decimals: 2 })})`}
                icon={CheckCircle2}
                description={`Baseline: ${analytics.baseline.good_answers}/${analytics.baseline.question_count} (${formatPercent(analytics.baseline.quality_percentage, { decimals: 2 })})`}
              />
            </div>
          </section>

          {/* Charts */}
          <AnalyticsCharts analytics={analytics} />

          {/* Optimization techniques & detailed comparison table */}
          <OptimizationBreakdown analytics={analytics} />

          {/* Per-question evaluation */}
          {analytics.per_question.length === 0 ? (
            <EmptyState
              heading="No per-question evaluation records"
              description="The analytics response did not contain per-question benchmark items."
            />
          ) : (
            <PerQuestionEvaluation perQuestion={analytics.per_question} />
          )}

          {/* Methodology & limitations */}
          <section
            aria-label="Benchmark methodology and limitations"
            className="surface-card p-5 sm:p-6"
          >
            <h3 className="text-base font-semibold text-espresso">
              Benchmark methodology &amp; limitations
            </h3>

            <div className="mt-4 grid gap-6 md:grid-cols-2">
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wider text-coffee">
                  Controlled comparison setup
                </h4>
                <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs leading-relaxed text-ink-muted sm:text-sm">
                  <li>
                    Evaluated on the same {formatNumber(analytics.metadata.question_count)} questions, same Gemini model ({analytics.metadata.model}), and same 20-entry knowledge base.
                  </li>
                  <li>
                    Baseline sends the complete 20-entry knowledge base on every request; optimized retrieves only the top 3 relevant entries via BM25 or uses deterministic routing.
                  </li>
                  <li>
                    Token counts reflect actual provider usage metadata; answer quality was manually scored against the same predefined rubric.
                  </li>
                </ul>
              </div>

              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wider text-coffee">
                  Recorded limitations
                </h4>
                <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs leading-relaxed text-ink-muted sm:text-sm">
                  {(analytics.metadata.limitations || []).map((limitation) => (
                    <li key={limitation}>{limitation}</li>
                  ))}
                  <li>
                    A 15-question evaluation set is small and does not guarantee equivalent production accuracy across unseen queries.
                  </li>
                </ul>
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  )
}
