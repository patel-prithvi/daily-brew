import { Cpu, Database, GitBranch, Zap } from 'lucide-react'
import { formatCurrencyINR, formatNumber, formatPercent } from '../../utils/formatters'

const OPTIMIZATION_TECHNIQUES = [
  {
    key: 'bm25_llm',
    title: 'BM25 retrieval',
    description:
      'Retrieves only the top 3 relevant knowledge base entries per query instead of sending all 20 entries.',
    icon: Database,
  },
  {
    key: 'order_status',
    title: 'Deterministic order-status routing',
    description:
      'Handles order-status inquiries directly with a support handoff message and zero LLM tokens.',
    icon: GitBranch,
  },
  {
    key: 'cache_hit',
    title: 'Eligible response caching',
    description:
      'Caches repeated identical queries in memory. Official 15-question benchmark had 0 cache hits (unique questions); caching was demonstrated separately in smoke and live tests.',
    icon: Zap,
  },
  {
    key: 'no_context',
    title: 'No-context fallback',
    description:
      'Returns a safe fallback for off-topic queries with zero KB matches without calling the LLM.',
    icon: Cpu,
  },
]

export default function OptimizationBreakdown({ analytics }) {
  const {
    baseline,
    optimized,
    comparison,
    route_distribution: routeDistribution,
  } = analytics

  const comparisonRows = [
    {
      metric: 'Total input tokens',
      baseline: formatNumber(baseline.total_input_tokens),
      optimized: formatNumber(optimized.total_input_tokens),
      improvement: `-${formatPercent(comparison.input_token_reduction_percentage, { decimals: 2 })}`,
    },
    {
      metric: 'Average input tokens',
      baseline: formatNumber(baseline.average_input_tokens, { decimals: 2 }),
      optimized: formatNumber(optimized.average_input_tokens, { decimals: 2 }),
      improvement: `-${formatPercent(comparison.input_token_reduction_percentage, { decimals: 2 })}`,
    },
    {
      metric: 'Total output tokens',
      baseline: formatNumber(baseline.total_output_tokens),
      optimized: formatNumber(optimized.total_output_tokens),
      improvement: `-${formatPercent(comparison.output_token_reduction_percentage, { decimals: 2 })}`,
    },
    {
      metric: 'Average output tokens',
      baseline: formatNumber(baseline.average_output_tokens, { decimals: 2 }),
      optimized: formatNumber(optimized.average_output_tokens, { decimals: 2 }),
      improvement: `-${formatPercent(comparison.output_token_reduction_percentage, { decimals: 2 })}`,
    },
    {
      metric: 'Total combined tokens',
      baseline: formatNumber(baseline.total_tokens),
      optimized: formatNumber(optimized.total_tokens),
      improvement: `-${formatPercent(comparison.total_token_reduction_percentage, { decimals: 2 })}`,
    },
    {
      metric: 'Average latency',
      baseline: `${baseline.average_latency_s.toFixed(2)} s`,
      optimized: `${optimized.average_latency_s.toFixed(2)} s`,
      improvement: `-${formatPercent(comparison.average_latency_reduction_percentage, { decimals: 2 })}`,
    },
    {
      metric: 'Median latency',
      baseline: `${baseline.median_latency_s.toFixed(2)} s`,
      optimized: `${optimized.median_latency_s.toFixed(2)} s`,
      improvement: `-${formatPercent(comparison.median_latency_reduction_percentage, { decimals: 2 })}`,
    },
    {
      metric: 'Logical LLM calls',
      baseline: formatNumber(baseline.logical_llm_calls),
      optimized: formatNumber(optimized.logical_llm_calls),
      improvement: `-${formatPercent(comparison.logical_llm_call_reduction_percentage, { decimals: 2 })}`,
    },
    {
      metric: 'API-free responses',
      baseline: formatNumber(baseline.api_free_responses),
      optimized: formatNumber(optimized.api_free_responses),
      improvement: `+${formatNumber(optimized.api_free_responses - baseline.api_free_responses)} responses`,
    },
    {
      metric: 'Estimated cost / 1,000 questions',
      baseline: formatCurrencyINR(baseline.estimated_cost_per_1000_inr, { decimals: 2 }),
      optimized: formatCurrencyINR(optimized.estimated_cost_per_1000_inr, { decimals: 2 }),
      improvement: `-${formatPercent(comparison.estimated_cost_reduction_percentage, { decimals: 2 })}`,
    },
    {
      metric: 'Correct answers',
      baseline: `${baseline.good_answers}/${baseline.question_count}`,
      optimized: `${optimized.good_answers}/${optimized.question_count}`,
      improvement: `+${formatNumber(optimized.good_answers - baseline.good_answers)} answer`,
    },
    {
      metric: 'Accuracy',
      baseline: formatPercent(baseline.quality_percentage, { decimals: 2 }),
      optimized: formatPercent(optimized.quality_percentage, { decimals: 2 }),
      improvement: `+${comparison.quality_improvement_percentage_points.toFixed(2)} pp`,
    },
  ]

  return (
    <div className="space-y-6">
      {/* Optimization strategies & route distribution */}
      <section
        aria-label="Optimization strategies and route distribution"
        className="surface-card p-5 sm:p-6"
      >
        <div className="max-w-3xl">
          <h3 className="text-base font-semibold text-espresso">
            Optimization techniques &amp; benchmark route distribution
          </h3>
          <p className="mt-1 text-xs leading-relaxed text-ink-muted">
            Four implemented capabilities vs. measured usage in the 15-question
            benchmark. Official benchmark savings came from BM25 retrieval and
            deterministic routing, with 0 cache hits.
          </p>
        </div>

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          {OPTIMIZATION_TECHNIQUES.map((tech) => {
            const Icon = tech.icon
            const count = routeDistribution?.[tech.key] ?? 0
            return (
              <div
                key={tech.key}
                className="flex flex-col justify-between rounded-lg border border-border bg-cream/50 p-4"
              >
                <div className="flex items-start gap-3">
                  <div
                    className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-cream-muted text-espresso"
                    aria-hidden="true"
                  >
                    <Icon className="h-4 w-4" />
                  </div>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h4 className="text-sm font-semibold text-espresso">
                        {tech.title}
                      </h4>
                      <span className="rounded-sm border border-border bg-surface px-2 py-0.5 font-mono text-[11px] font-medium text-ink">
                        {tech.key}: {formatNumber(count)}
                      </span>
                    </div>
                    <p className="mt-1.5 text-xs leading-relaxed text-ink-muted">
                      {tech.description}
                    </p>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      </section>

      {/* Detailed benchmark comparison table */}
      <section
        aria-label="Detailed benchmark comparison table"
        className="surface-card overflow-hidden"
      >
        <div className="border-b border-border px-5 py-4 sm:px-6">
          <h3 className="text-base font-semibold text-espresso">
            Detailed benchmark comparison
          </h3>
          <p className="mt-0.5 text-xs text-ink-muted">
            Side-by-side metrics from the official 15-question evaluation
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-border bg-cream/70 text-xs font-semibold uppercase tracking-wide text-ink-muted">
                <th className="px-4 py-3 sm:px-6">Metric</th>
                <th className="px-4 py-3 text-right">Baseline</th>
                <th className="px-4 py-3 text-right">Optimized</th>
                <th className="px-4 py-3 text-right sm:px-6">Improvement</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {comparisonRows.map((row) => (
                <tr key={row.metric} className="hover:bg-cream/40">
                  <td className="px-4 py-3 font-medium text-ink sm:px-6">
                    {row.metric}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right font-mono text-xs text-ink-muted sm:text-sm">
                    {row.baseline}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right font-mono text-xs font-semibold text-espresso sm:text-sm">
                    {row.optimized}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right font-mono text-xs font-semibold text-forest-dark sm:px-6">
                    {row.improvement}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
