import { formatCurrencyINR, formatNumber, formatPercent } from '../../utils/formatters'

function ComparisonBarPair({
  label,
  baselineValue,
  optimizedValue,
  baselineText,
  optimizedText,
  reductionPct,
}) {
  const maxVal = Math.max(Number(baselineValue) || 0, Number(optimizedValue) || 0, 1)
  const baselineWidth = ((Number(baselineValue) || 0) / maxVal) * 100
  const optimizedWidth = ((Number(optimizedValue) || 0) / maxVal) * 100

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <span className="text-sm font-medium text-espresso">{label}</span>
        {typeof reductionPct === 'number' && (
          <span className="rounded-sm border border-forest/25 bg-forest/10 px-2 py-0.5 text-xs font-semibold text-forest-dark">
            -{formatPercent(reductionPct, { decimals: 2 })}
          </span>
        )}
      </div>

      <div className="space-y-1.5 text-xs">
        <div className="flex items-center gap-3">
          <span className="w-20 shrink-0 text-ink-muted">Baseline</span>
          <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-cream-muted">
            <div
              style={{ width: `${baselineWidth}%` }}
              className="h-full rounded-full bg-latte"
            />
          </div>
          <span className="w-24 shrink-0 text-right font-mono font-medium text-ink">
            {baselineText}
          </span>
        </div>

        <div className="flex items-center gap-3">
          <span className="w-20 shrink-0 text-ink-muted">Optimized</span>
          <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-cream-muted">
            <div
              style={{ width: `${optimizedWidth}%` }}
              className="h-full rounded-full bg-forest"
            />
          </div>
          <span className="w-24 shrink-0 text-right font-mono font-semibold text-espresso">
            {optimizedText}
          </span>
        </div>
      </div>
    </div>
  )
}

export default function AnalyticsCharts({ analytics }) {
  const { baseline, optimized, comparison, pricing_assumptions: pricing } = analytics

  const estimatedSavingsInr = Math.max(
    0,
    (baseline.estimated_cost_per_1000_inr ?? 0) -
      (optimized.estimated_cost_per_1000_inr ?? 0),
  )

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      {/* Estimated cost comparison */}
      <section
        aria-label="Estimated cost comparison"
        className="surface-card flex flex-col justify-between space-y-4 p-5 sm:p-6"
      >
        <div className="space-y-1">
          <h3 className="text-base font-semibold text-espresso">
            Estimated cost per 1,000 questions (INR)
          </h3>
          <p className="text-xs text-ink-muted">
            Estimated savings of{' '}
            <strong className="font-semibold text-espresso">
              {formatCurrencyINR(estimatedSavingsInr, { decimals: 2 })}
            </strong>{' '}
            per 1,000 questions ({formatPercent(comparison.estimated_cost_reduction_percentage, { decimals: 2 })} reduction)
          </p>
        </div>

        <ComparisonBarPair
          label="Estimated inference cost / 1k questions"
          baselineValue={baseline.estimated_cost_per_1000_inr}
          optimizedValue={optimized.estimated_cost_per_1000_inr}
          baselineText={formatCurrencyINR(baseline.estimated_cost_per_1000_inr, {
            decimals: 2,
          })}
          optimizedText={formatCurrencyINR(optimized.estimated_cost_per_1000_inr, {
            decimals: 2,
          })}
          reductionPct={comparison.estimated_cost_reduction_percentage}
        />

        <div className="rounded-lg border border-border bg-cream/60 p-3.5 text-xs leading-relaxed text-ink-muted">
          <p className="font-semibold text-espresso">Cost estimation notes</p>
          <ul className="mt-1.5 list-disc space-y-1 pl-4">
            <li>
              Calculated from recorded provider token usage with separate rates:
              ${pricing.input_usd_per_million_tokens.toFixed(2)}/1M input tokens
              and ${pricing.output_usd_per_million_tokens.toFixed(2)}/1M output
              tokens ({pricing.model}).
            </li>
            <li>
              INR conversion uses the documented illustrative rate (1 USD = ₹
              {formatNumber(pricing.usd_to_inr_rate)}).
            </li>
            <li>
              These are modeled estimates, not actual invoices; taxes and
              infrastructure costs are excluded.
            </li>
          </ul>
        </div>
      </section>

      {/* Token consumption comparison */}
      <section
        aria-label="Token consumption comparison"
        className="surface-card space-y-5 p-5 sm:p-6"
      >
        <div>
          <h3 className="text-base font-semibold text-espresso">
            Token consumption comparison
          </h3>
          <p className="mt-0.5 text-xs text-ink-muted">
            Total tokens across the 15 evaluation questions
          </p>
        </div>

        <div className="space-y-5">
          <ComparisonBarPair
            label="Total input tokens"
            baselineValue={baseline.total_input_tokens}
            optimizedValue={optimized.total_input_tokens}
            baselineText={formatNumber(baseline.total_input_tokens)}
            optimizedText={formatNumber(optimized.total_input_tokens)}
            reductionPct={comparison.input_token_reduction_percentage}
          />

          <ComparisonBarPair
            label="Total output tokens"
            baselineValue={baseline.total_output_tokens}
            optimizedValue={optimized.total_output_tokens}
            baselineText={formatNumber(baseline.total_output_tokens)}
            optimizedText={formatNumber(optimized.total_output_tokens)}
            reductionPct={comparison.output_token_reduction_percentage}
          />

          <ComparisonBarPair
            label="Total combined tokens"
            baselineValue={baseline.total_tokens}
            optimizedValue={optimized.total_tokens}
            baselineText={formatNumber(baseline.total_tokens)}
            optimizedText={formatNumber(optimized.total_tokens)}
            reductionPct={comparison.total_token_reduction_percentage}
          />
        </div>
      </section>

      {/* Latency comparison */}
      <section
        aria-label="Latency comparison"
        className="surface-card flex flex-col justify-between space-y-4 p-5 sm:p-6"
      >
        <div>
          <h3 className="text-base font-semibold text-espresso">
            Latency comparison
          </h3>
          <p className="mt-0.5 text-xs text-ink-muted">
            Observed end-to-end response times in seconds
          </p>
        </div>

        <div className="space-y-4">
          <ComparisonBarPair
            label="Average latency"
            baselineValue={baseline.average_latency_s}
            optimizedValue={optimized.average_latency_s}
            baselineText={`${baseline.average_latency_s.toFixed(2)} s`}
            optimizedText={`${optimized.average_latency_s.toFixed(2)} s`}
            reductionPct={comparison.average_latency_reduction_percentage}
          />

          <ComparisonBarPair
            label="Median latency"
            baselineValue={baseline.median_latency_s}
            optimizedValue={optimized.median_latency_s}
            baselineText={`${baseline.median_latency_s.toFixed(2)} s`}
            optimizedText={`${optimized.median_latency_s.toFixed(2)} s`}
            reductionPct={comparison.median_latency_reduction_percentage}
          />
        </div>

        <p className="rounded-lg border border-border bg-cream/60 p-3 text-xs leading-relaxed text-ink-muted">
          Baseline measurements included bounded retry waiting on transient
          503 provider errors. The observed latency improvement should not be
          attributed solely to BM25 retrieval or prompt optimizations.
        </p>
      </section>

      {/* Answer quality comparison */}
      <section
        aria-label="Answer quality comparison"
        className="surface-card flex flex-col justify-between space-y-4 p-5 sm:p-6"
      >
        <div>
          <h3 className="text-base font-semibold text-espresso">
            Answer quality comparison
          </h3>
          <p className="mt-0.5 text-xs text-ink-muted">
            Manual evaluation against the predefined expected-answer rubric
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="rounded-lg border border-border bg-cream/60 p-4">
            <p className="text-xs font-medium uppercase tracking-wide text-ink-muted">
              Baseline
            </p>
            <p className="mt-1 text-2xl font-semibold text-espresso">
              {baseline.good_answers} / {baseline.question_count}
            </p>
            <p className="mt-0.5 font-mono text-xs text-ink-muted">
              {formatPercent(baseline.quality_percentage, { decimals: 2 })} accuracy
            </p>
          </div>

          <div className="rounded-lg border border-forest/25 bg-forest/10 p-4">
            <p className="text-xs font-medium uppercase tracking-wide text-forest-dark">
              Optimized
            </p>
            <p className="mt-1 text-2xl font-semibold text-espresso">
              {optimized.good_answers} / {optimized.question_count}
            </p>
            <p className="mt-0.5 font-mono text-xs text-forest-dark">
              {formatPercent(optimized.quality_percentage, { decimals: 2 })} accuracy
            </p>
          </div>
        </div>

        <p className="rounded-lg border border-border bg-cream/60 p-3 text-xs leading-relaxed text-ink-muted">
          Both runs were manually scored against the same predefined rubric. The
          baseline failed one question (Q8) because its response lacked required
          empathy for an upset customer, whereas the optimized answer satisfied
          the rubric.
        </p>
      </section>
    </div>
  )
}
