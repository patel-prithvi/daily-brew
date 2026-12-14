import { ChevronDown, ChevronUp } from 'lucide-react'
import { useState } from 'react'
import EmptyState from '../ui/EmptyState'
import StatusBadge from '../ui/StatusBadge'
import { formatNumber } from '../../utils/formatters'

const QUESTION_FILTERS = [
  { value: 'all', label: 'All questions' },
  { value: 'improved', label: 'Improved answer quality' },
  { value: 'api_free', label: 'API-free responses' },
]

export default function PerQuestionEvaluation({ perQuestion = [] }) {
  const [filter, setFilter] = useState('all')
  const [expandedIndices, setExpandedIndices] = useState({})

  const indexedQuestions = perQuestion.map((item, idx) => ({
    ...item,
    questionNumber: idx + 1,
  }))

  const filteredQuestions = indexedQuestions.filter((item) => {
    if (filter === 'improved') {
      return (item.optimized_quality_score ?? 0) > (item.baseline_quality_score ?? 0)
    }
    if (filter === 'api_free') {
      return item.optimized_route !== 'bm25_llm'
    }
    return true
  })

  function toggleQuestion(questionNumber) {
    setExpandedIndices((prev) => ({
      ...prev,
      [questionNumber]: !prev[questionNumber],
    }))
  }

  return (
    <section aria-label="Per-question evaluation" className="surface-card p-5 sm:p-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h3 className="text-base font-semibold text-espresso">
            Per-question evaluation ({formatNumber(filteredQuestions.length)} of{' '}
            {formatNumber(indexedQuestions.length)})
          </h3>
          <p className="mt-0.5 text-xs text-ink-muted">
            Expand any question to compare baseline and optimized answers,
            tokens, latency, and rubric scores.
          </p>
        </div>

        <div
          role="group"
          aria-label="Filter benchmark questions"
          className="inline-flex flex-wrap gap-1 rounded-lg border border-border bg-cream p-1"
        >
          {QUESTION_FILTERS.map((tab) => {
            const isActive = filter === tab.value
            return (
              <button
                key={tab.value}
                type="button"
                aria-pressed={isActive}
                onClick={() => setFilter(tab.value)}
                className={`min-h-8 rounded-md px-3 py-1 text-xs font-medium transition-colors ${
                  isActive
                    ? 'bg-espresso text-cream'
                    : 'text-ink-muted hover:bg-cream-muted hover:text-espresso'
                }`}
              >
                {tab.label}
              </button>
            )
          })}
        </div>
      </div>

      {filteredQuestions.length === 0 ? (
        <div className="mt-5">
          <EmptyState
            heading="No matching questions"
            description="No benchmark questions match the selected filter."
          />
        </div>
      ) : (
        <div className="mt-5 space-y-3">
          {filteredQuestions.map((item) => {
            const isExpanded = Boolean(expandedIndices[item.questionNumber])
            const qualityImproved =
              (item.optimized_quality_score ?? 0) >
              (item.baseline_quality_score ?? 0)

            return (
              <article
                key={item.questionNumber}
                className="overflow-hidden rounded-lg border border-border bg-cream/40"
              >
                <button
                  type="button"
                  onClick={() => toggleQuestion(item.questionNumber)}
                  aria-expanded={isExpanded}
                  className="flex w-full cursor-pointer items-start justify-between gap-3 px-4 py-3.5 text-left transition-colors hover:bg-cream-muted/70"
                >
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-espresso">
                        Q{item.questionNumber}
                      </span>
                      <StatusBadge status={item.optimized_route} />
                      {qualityImproved && (
                        <span className="rounded-sm border border-forest/25 bg-forest/10 px-2 py-0.5 text-[11px] font-medium text-forest-dark">
                          Quality improved ({item.baseline_quality_score} →{' '}
                          {item.optimized_quality_score})
                        </span>
                      )}
                      {item.optimized_route !== 'bm25_llm' && (
                        <span className="rounded-sm border border-coffee/25 bg-coffee/10 px-2 py-0.5 text-[11px] font-medium text-coffee-dark">
                          API-free
                        </span>
                      )}
                    </div>
                    <p className="break-words text-sm font-medium text-ink">
                      {item.question}
                    </p>
                  </div>

                  <div className="flex shrink-0 items-center gap-3 text-xs text-ink-muted">
                    <span className="hidden font-mono sm:inline">
                      {formatNumber(item.baseline_input_tokens)} →{' '}
                      {formatNumber(item.optimized_input_tokens)} in
                    </span>
                    {isExpanded ? (
                      <ChevronUp className="h-4 w-4 text-espresso" aria-hidden="true" />
                    ) : (
                      <ChevronDown className="h-4 w-4 text-espresso" aria-hidden="true" />
                    )}
                  </div>
                </button>

                {isExpanded && (
                  <div className="space-y-4 border-t border-border bg-surface p-4">
                    <div className="grid gap-4 lg:grid-cols-2">
                      {/* Baseline card */}
                      <div className="space-y-2 rounded-lg border border-border bg-cream/50 p-3.5">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
                            Baseline
                          </span>
                          <span className="font-mono text-xs text-ink-muted">
                            Score: {item.baseline_quality_score}/1
                          </span>
                        </div>
                        <p className="whitespace-pre-wrap break-words text-sm leading-relaxed text-ink">
                          {item.baseline_answer}
                        </p>
                        <div className="flex flex-wrap gap-3 border-t border-border pt-2 font-mono text-xs text-ink-muted">
                          <span>In: {formatNumber(item.baseline_input_tokens)}</span>
                          <span>Out: {formatNumber(item.baseline_output_tokens)}</span>
                          <span>Latency: {item.baseline_latency_s.toFixed(2)} s</span>
                        </div>
                      </div>

                      {/* Optimized card */}
                      <div className="space-y-2 rounded-lg border border-forest/25 bg-forest/5 p-3.5">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold uppercase tracking-wide text-forest-dark">
                            Optimized ({item.optimized_route})
                          </span>
                          <span className="font-mono text-xs font-medium text-forest-dark">
                            Score: {item.optimized_quality_score}/1
                          </span>
                        </div>
                        <p className="whitespace-pre-wrap break-words text-sm leading-relaxed text-ink">
                          {item.optimized_answer}
                        </p>
                        <div className="flex flex-wrap gap-3 border-t border-forest/15 pt-2 font-mono text-xs text-ink-muted">
                          <span>In: {formatNumber(item.optimized_input_tokens)}</span>
                          <span>Out: {formatNumber(item.optimized_output_tokens)}</span>
                          <span>Latency: {item.optimized_latency_s.toFixed(2)} s</span>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </article>
            )
          })}
        </div>
      )}
    </section>
  )
}
