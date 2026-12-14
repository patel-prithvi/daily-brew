import { Coffee } from 'lucide-react'
import Button from '../ui/Button'
import ResponseDetails from './ResponseDetails'
import SupportRequestCard from './SupportRequestCard'

export default function ChatMessage({
  message,
  isLatestAssistantMessage = false,
  actionsDisabled = false,
  onQuickReply,
  supportDraft,
  onSupportDraftChange,
}) {
  const isUser = message.role === 'user'

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="w-fit max-w-[85%] rounded-2xl rounded-br-sm bg-latte/55 px-4 py-2.5 text-sm leading-relaxed text-espresso sm:max-w-[75%]">
          <p className="whitespace-pre-wrap break-words [overflow-wrap:anywhere]">
            {message.text}
          </p>
        </div>
      </div>
    )
  }

  const showSupportOfferActions =
    isLatestAssistantMessage &&
    message.actionMeta?.pending_support_offer === true

  return (
    <div className="flex items-start gap-3">
      <div
        className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-espresso text-cream"
        aria-hidden="true"
      >
        <Coffee className="h-3.5 w-3.5" />
      </div>

      <div className="min-w-0 flex-1 text-sm leading-relaxed text-ink">
        <p className="whitespace-pre-wrap break-words [overflow-wrap:anywhere]">
          {message.text}
        </p>

        {showSupportOfferActions && (
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={actionsDisabled}
              onClick={() => onQuickReply?.('Yes')}
            >
              Contact support
            </Button>
            <Button
              variant="ghost"
              size="sm"
              disabled={actionsDisabled}
              onClick={() => onQuickReply?.('No thanks')}
            >
              No, thanks
            </Button>
          </div>
        )}

        {message.actionMeta?.support_request && (
          <SupportRequestCard
            messageId={message.id}
            supportRequest={message.actionMeta.support_request}
            editedDraft={supportDraft}
            onDraftChange={onSupportDraftChange}
          />
        )}

        <ResponseDetails meta={message.meta} messageText={message.text} />
      </div>
    </div>
  )
}
