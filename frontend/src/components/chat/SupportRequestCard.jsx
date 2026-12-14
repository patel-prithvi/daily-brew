import { Info } from 'lucide-react'
import CopyButton from '../ui/CopyButton'

export default function SupportRequestCard({
  messageId,
  supportRequest,
  editedDraft,
  onDraftChange,
}) {
  if (!supportRequest) return null

  const currentDraft = editedDraft ?? supportRequest.draft_message ?? ''
  const hasCopyableText = Boolean(currentDraft.trim())
  const inputId = `support-draft-${messageId}`

  return (
    <div className="mt-2.5 space-y-2.5 rounded-xl border border-border bg-surface p-3 text-xs shadow-card sm:p-3.5">
      <div>
        <p className="text-sm font-semibold text-espresso">
          Prepared support request
        </p>
        <p className="mt-1 text-ink">
          <span className="font-medium text-ink-muted">Subject:</span>{' '}
          {supportRequest.subject}
        </p>
        {supportRequest.issue && (
          <p className="mt-1 break-words text-ink">
            <span className="font-medium text-ink-muted">Customer issue:</span>{' '}
            {supportRequest.issue}
          </p>
        )}
      </div>

      <div>
        <label
          htmlFor={inputId}
          className="mb-1 block font-medium text-espresso"
        >
          Editable message
        </label>
        <textarea
          id={inputId}
          rows={3}
          value={currentDraft}
          onChange={(e) => onDraftChange?.(e.target.value)}
          className="input-base min-h-[76px] resize-y text-xs leading-relaxed"
        />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <CopyButton
          text={hasCopyableText ? currentDraft : ''}
          label="Copy support request"
          copiedLabel="Copied"
          failedLabel="Copy failed"
          variant="primary"
          size="sm"
        />
      </div>

      <p className="flex items-start gap-1.5 text-[11px] leading-relaxed text-ink-muted">
        <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-coffee" aria-hidden="true" />
        <span>
          Demo mode: no live agent has been contacted and no ticket has been
          created.
        </span>
      </p>
    </div>
  )
}
