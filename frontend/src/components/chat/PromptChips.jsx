const SUGGESTED_QUESTIONS = [
  'How do I make cold brew?',
  'Explore Daily Brew coffee.',
  'How much caffeine is in cold brew?',
  'Where is my order?',
]

export default function PromptChips({ onSelect, disabled = false }) {
  return (
    <div
      className="grid gap-2.5 sm:grid-cols-2"
      role="group"
      aria-label="Suggested prompts"
    >
      {SUGGESTED_QUESTIONS.map((question) => (
        <button
          key={question}
          type="button"
          disabled={disabled}
          onClick={() => onSelect?.(question)}
          className="cursor-pointer rounded-xl border border-border bg-surface px-4 py-3 text-left text-xs font-medium text-espresso shadow-card transition-colors hover:border-coffee/50 hover:bg-cream-muted disabled:cursor-not-allowed disabled:opacity-55 sm:text-sm"
        >
          {question}
        </button>
      ))}
    </div>
  )
}
