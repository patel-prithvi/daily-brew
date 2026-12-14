import {
  Check,
  MessageSquare,
  MoreHorizontal,
  PanelLeftClose,
  Pencil,
  Plus,
  Trash2,
  X,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import Button from '../ui/Button'

export default function ConversationHistoryPanel({
  conversations,
  activeConversationId,
  onNewChat,
  onSelectConversation,
  onRenameConversation,
  onDeleteConversation,
  onClearAll,
  onCloseSidebar,
  isMobileDrawer = false,
  closeButtonRef,
  disabled = false,
}) {
  const [openMenuId, setOpenMenuId] = useState(null)
  const [editingId, setEditingId] = useState(null)
  const [draftTitle, setDraftTitle] = useState('')
  const [confirmClear, setConfirmClear] = useState(false)
  const menuContainerRef = useRef(null)

  useEffect(() => {
    if (!openMenuId) return

    function handlePointerDown(event) {
      if (
        menuContainerRef.current &&
        !menuContainerRef.current.contains(event.target)
      ) {
        setOpenMenuId(null)
      }
    }

    function handleKeyDown(event) {
      if (event.key === 'Escape') {
        setOpenMenuId(null)
      }
    }

    document.addEventListener('mousedown', handlePointerDown)
    window.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('mousedown', handlePointerDown)
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [openMenuId])

  function startEditing(conv) {
    setOpenMenuId(null)
    setEditingId(conv.id)
    setDraftTitle(conv.title)
  }

  function cancelEditing() {
    setEditingId(null)
    setDraftTitle('')
  }

  function commitEditing(id) {
    const trimmed = draftTitle.trim()
    if (trimmed) {
      onRenameConversation?.(id, trimmed)
    }
    setEditingId(null)
    setDraftTitle('')
  }

  return (
    <aside
      aria-label="Conversation history"
      className="flex h-full flex-col border-r border-border bg-cream-muted/80 text-ink"
    >
      {/* Top bar */}
      <div className="flex items-center justify-between gap-2 border-b border-border px-3.5 py-3">
        <h2 className="text-sm font-semibold tracking-tight text-espresso">
          Your chats
        </h2>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => {
              setConfirmClear(false)
              setOpenMenuId(null)
              onNewChat?.()
            }}
            aria-label="New chat"
            title="New chat"
            className="inline-flex h-8 w-8 items-center justify-center rounded-md text-espresso transition-colors hover:bg-latte/40"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
          </button>

          {onCloseSidebar && (
            <button
              ref={closeButtonRef}
              type="button"
              onClick={onCloseSidebar}
              aria-label={
                isMobileDrawer
                  ? 'Close conversation history'
                  : 'Collapse sidebar'
              }
              title={
                isMobileDrawer
                  ? 'Close conversation history'
                  : 'Collapse sidebar'
              }
              className="inline-flex h-8 w-8 items-center justify-center rounded-md text-espresso transition-colors hover:bg-latte/40"
            >
              {isMobileDrawer ? (
                <X className="h-4 w-4" aria-hidden="true" />
              ) : (
                <PanelLeftClose className="h-4 w-4" aria-hidden="true" />
              )}
            </button>
          )}
        </div>
      </div>

      {/* Scrollable conversation list */}
      <div
        ref={menuContainerRef}
        className="thin-scrollbar min-h-0 flex-1 overflow-y-auto overscroll-contain px-2 py-2.5"
      >
        {conversations.length === 0 ? (
          <div className="px-3 py-10 text-center">
            <MessageSquare
              className="mx-auto h-5 w-5 text-ink-muted/60"
              aria-hidden="true"
            />
            <p className="mt-2 text-xs font-medium text-espresso">
              No saved chats yet
            </p>
            <p className="mt-1 text-[11px] leading-relaxed text-ink-muted">
              Start a conversation to see your history here.
            </p>
          </div>
        ) : (
          <ul className="space-y-0.5">
            {conversations.map((conv) => {
              const isActive = conv.id === activeConversationId
              const isEditing = editingId === conv.id
              const isMenuOpen = openMenuId === conv.id

              return (
                <li
                  key={conv.id}
                  className={`relative rounded-lg transition-colors ${
                    isActive
                      ? 'bg-latte/50 font-medium text-espresso'
                      : 'text-ink hover:bg-latte/25'
                  }`}
                >
                  {isEditing ? (
                    <div className="flex items-center gap-1 p-1.5">
                      <label htmlFor={`rename-${conv.id}`} className="sr-only">
                        Rename conversation
                      </label>
                      <input
                        id={`rename-${conv.id}`}
                        type="text"
                        value={draftTitle}
                        maxLength={60}
                        autoFocus
                        onChange={(e) => setDraftTitle(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') {
                            e.preventDefault()
                            commitEditing(conv.id)
                          } else if (e.key === 'Escape') {
                            cancelEditing()
                          }
                        }}
                        className="input-base min-h-8 flex-1 px-2 py-1 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => commitEditing(conv.id)}
                        aria-label="Save title"
                        className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-md text-forest-dark hover:bg-forest/10"
                      >
                        <Check className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                      <button
                        type="button"
                        onClick={cancelEditing}
                        aria-label="Cancel rename"
                        className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-md text-ink-muted hover:bg-cream"
                      >
                        <X className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                    </div>
                  ) : (
                    <div className="flex items-center gap-1 px-2.5 py-1.5">
                      <button
                        type="button"
                        onClick={() => {
                          setConfirmClear(false)
                          setOpenMenuId(null)
                          onSelectConversation?.(conv.id)
                        }}
                        aria-current={isActive ? 'true' : undefined}
                        title={conv.title}
                        className="min-w-0 flex-1 cursor-pointer truncate py-1 text-left text-xs text-espresso"
                      >
                        {conv.title}
                      </button>

                      <button
                        type="button"
                        disabled={disabled}
                        aria-expanded={isMenuOpen}
                        aria-haspopup="menu"
                        aria-label={`Actions for ${conv.title}`}
                        onClick={() =>
                          setOpenMenuId((prev) =>
                            prev === conv.id ? null : conv.id,
                          )
                        }
                        className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-md text-ink-muted transition-colors hover:bg-surface/80 hover:text-espresso disabled:opacity-45"
                      >
                        <MoreHorizontal
                          className="h-4 w-4"
                          aria-hidden="true"
                        />
                      </button>
                    </div>
                  )}

                  {isMenuOpen && !isEditing && (
                    <div
                      role="menu"
                      aria-label={`Conversation actions for ${conv.title}`}
                      className="absolute right-2 top-9 z-20 w-36 rounded-lg border border-border bg-surface p-1 shadow-elevated"
                    >
                      <button
                        type="button"
                        role="menuitem"
                        onClick={() => startEditing(conv)}
                        className="flex w-full items-center gap-2 rounded-md px-2.5 py-1.5 text-left text-xs font-medium text-espresso hover:bg-cream-muted"
                      >
                        <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>Rename</span>
                      </button>
                      <button
                        type="button"
                        role="menuitem"
                        onClick={() => {
                          setOpenMenuId(null)
                          setConfirmClear(false)
                          onDeleteConversation?.(conv.id)
                        }}
                        className="flex w-full items-center gap-2 rounded-md px-2.5 py-1.5 text-left text-xs font-medium text-red-700 hover:bg-red-50"
                      >
                        <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>Delete</span>
                      </button>
                    </div>
                  )}
                </li>
              )
            })}
          </ul>
        )}
      </div>

      {/* Bottom footer: Clear history & local notice */}
      <div className="space-y-2.5 border-t border-border px-3 py-3">
        {conversations.length > 0 && (
          <div>
            {confirmClear ? (
              <div className="space-y-2 rounded-lg border border-red-200 bg-red-50 p-2.5 text-xs">
                <p className="font-medium text-red-900">
                  Clear all saved chats?
                </p>
                <div className="flex items-center gap-2">
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => {
                      setConfirmClear(false)
                      onClearAll?.()
                    }}
                    className="border-red-700 bg-red-700 text-white hover:bg-red-800"
                  >
                    Confirm clear
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setConfirmClear(false)}
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setConfirmClear(true)}
                className="flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-xs font-medium text-red-800 transition-colors hover:bg-red-50"
              >
                <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Clear history</span>
              </button>
            )}
          </div>
        )}

        <p className="text-[11px] leading-relaxed text-ink-muted">
          Saved locally in this browser only. Do not enter sensitive personal
          information.
        </p>
      </div>
    </aside>
  )
}
