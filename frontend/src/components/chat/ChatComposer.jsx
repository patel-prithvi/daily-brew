import { ArrowUp, Loader2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'

const MAX_QUESTION_LENGTH = 1000
const MAX_TEXTAREA_HEIGHT = 144

export default function ChatComposer({
  value,
  onChange,
  onSubmit,
  disabled = false,
  loading = false,
}) {
  const [validationError, setValidationError] = useState('')
  const textareaRef = useRef(null)

  const trimmedLength = value.trim().length
  const rawLength = value.length
  const isTooLong = trimmedLength > MAX_QUESTION_LENGTH
  const showCounter = rawLength >= 800 || isTooLong

  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, MAX_TEXTAREA_HEIGHT)}px`
  }, [value])

  function handleAttemptSubmit() {
    if (disabled || loading) return

    const trimmed = value.trim()
    if (!trimmed) {
      setValidationError('Please enter a message before sending.')
      return
    }
    if (trimmed.length > MAX_QUESTION_LENGTH) {
      setValidationError(
        `Messages must be ${MAX_QUESTION_LENGTH} characters or fewer.`,
      )
      return
    }

    setValidationError('')
    onSubmit?.(trimmed)
  }

  function handleFormSubmit(event) {
    event.preventDefault()
    handleAttemptSubmit()
  }

  function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      handleAttemptSubmit()
    }
  }

  function handleInputChange(event) {
    if (validationError) setValidationError('')
    onChange?.(event.target.value)
  }

  return (
    <form onSubmit={handleFormSubmit} className="space-y-1.5" noValidate>
      <label htmlFor="brew-buddy-input" className="sr-only">
        Message Brew Buddy
      </label>

      <div className="flex items-end gap-2 rounded-2xl border border-border-strong bg-surface px-3.5 py-2 shadow-card focus-within:border-espresso focus-within:ring-2 focus-within:ring-espresso/15">
        <textarea
          ref={textareaRef}
          id="brew-buddy-input"
          rows={1}
          value={value}
          onChange={handleInputChange}
          onKeyDown={handleKeyDown}
          disabled={disabled || loading}
          placeholder="Message Brew Buddy..."
          aria-invalid={Boolean(validationError || isTooLong) || undefined}
          aria-describedby="brew-buddy-composer-hint"
          className="max-h-36 min-h-[24px] flex-1 resize-none overflow-y-auto bg-transparent py-1.5 text-sm leading-relaxed text-ink placeholder:text-ink-muted focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
        />

        <button
          type="submit"
          disabled={disabled || loading || isTooLong}
          aria-label={loading ? 'Sending message' : 'Send message'}
          title="Send message"
          className="inline-flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full bg-espresso text-cream transition-colors hover:bg-espresso-deep disabled:cursor-not-allowed disabled:opacity-45"
        >
          {loading ? (
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
          ) : (
            <ArrowUp className="h-4 w-4" aria-hidden="true" />
          )}
        </button>
      </div>

      {(validationError || showCounter) && (
        <div
          id="brew-buddy-composer-hint"
          className="flex flex-wrap items-center justify-between gap-2 px-1 text-xs"
        >
          <div>
            {validationError && (
              <span role="alert" className="font-medium text-red-700">
                {validationError}
              </span>
            )}
          </div>
          {showCounter && (
            <span
              className={`font-mono ${
                isTooLong ? 'font-semibold text-red-700' : 'text-ink-muted'
              }`}
            >
              {rawLength}/{MAX_QUESTION_LENGTH}
            </span>
          )}
        </div>
      )}
    </form>
  )
}
