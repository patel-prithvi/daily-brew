import {
  AlertTriangle,
  Coffee,
  Loader2,
  PanelLeftOpen,
  SquarePen,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import ChatComposer from '../components/chat/ChatComposer'
import ChatMessage from '../components/chat/ChatMessage'
import ConversationHistoryPanel from '../components/chat/ConversationHistoryPanel'
import PromptChips from '../components/chat/PromptChips'
import ErrorBanner from '../components/ui/ErrorBanner'
import { askBrewBuddy } from '../services/api'
import {
  createChatMessage,
  createConversation,
  generateConversationTitle,
  loadChatState,
  saveChatState,
  sortConversationsByRecent,
} from '../utils/chatStorage'

export default function BrewBuddyPage() {
  const [initialLoad] = useState(() => loadChatState())
  const [conversations, setConversations] = useState(initialLoad.conversations)
  const [activeConversationId, setActiveConversationId] = useState(
    initialLoad.activeConversationId,
  )
  const [supportDrafts, setSupportDrafts] = useState(
    initialLoad.supportDrafts || {},
  )
  const [storageWarning, setStorageWarning] = useState(initialLoad.warning)

  const [desktopSidebarOpen, setDesktopSidebarOpen] = useState(true)
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false)

  const [inputValue, setInputValue] = useState('')
  const [loading, setLoading] = useState(false)
  const [errorState, setErrorState] = useState(null)

  const conversationsRef = useRef(conversations)
  const supportDraftsRef = useRef(supportDrafts)
  const abortControllerRef = useRef(null)
  const requestEpochRef = useRef(0)
  const bottomRef = useRef(null)

  const mobileToggleBtnRef = useRef(null)
  const mobileCloseBtnRef = useRef(null)
  const mobileDrawerRef = useRef(null)
  const wasMobileOpenRef = useRef(false)

  useEffect(() => {
    conversationsRef.current = conversations
  }, [conversations])

  useEffect(() => {
    supportDraftsRef.current = supportDrafts
  }, [supportDrafts])

  useEffect(() => {
    return () => {
      abortControllerRef.current?.abort()
    }
  }, [])

  // Mobile drawer accessibility: scroll lock, focus transfer, focus trap, Escape, focus restore
  useEffect(() => {
    if (!mobileDrawerOpen) {
      if (wasMobileOpenRef.current) {
        wasMobileOpenRef.current = false
        mobileToggleBtnRef.current?.focus()
      }
      return
    }

    wasMobileOpenRef.current = true
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'

    const focusTimer = window.setTimeout(() => {
      mobileCloseBtnRef.current?.focus()
    }, 0)

    function handleKeyDown(event) {
      if (event.key === 'Escape') {
        setMobileDrawerOpen(false)
        return
      }

      if (event.key === 'Tab' && mobileDrawerRef.current) {
        const focusables = mobileDrawerRef.current.querySelectorAll(
          'button:not([disabled]), [href], input:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
        )
        if (focusables.length === 0) return
        const first = focusables[0]
        const last = focusables[focusables.length - 1]
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault()
          last.focus()
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault()
          first.focus()
        }
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => {
      window.clearTimeout(focusTimer)
      window.removeEventListener('keydown', handleKeyDown)
      document.body.style.overflow = previousOverflow
    }
  }, [mobileDrawerOpen])

  const activeConversation =
    conversations.find((c) => c.id === activeConversationId) || null
  const activeMessages = activeConversation?.messages ?? []

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [activeMessages.length, activeConversationId, loading, errorState])

  function commitAndPersist(
    nextConversations,
    nextActiveId,
    nextDrafts = supportDraftsRef.current,
  ) {
    const sorted = sortConversationsByRecent(nextConversations)
    conversationsRef.current = sorted
    supportDraftsRef.current = nextDrafts
    setConversations(sorted)
    setActiveConversationId(nextActiveId)
    setSupportDrafts(nextDrafts)

    const result = saveChatState({
      conversations: sorted,
      activeConversationId: nextActiveId,
      supportDrafts: nextDrafts,
    })
    setStorageWarning(result.warning)
  }

  function cancelPendingRequest() {
    requestEpochRef.current += 1
    abortControllerRef.current?.abort()
    abortControllerRef.current = null
    setLoading(false)
    setErrorState(null)
  }

  async function submitQuestion(
    rawQuestion,
    { isRetry = false, retryHistory = null } = {},
  ) {
    if (loading) return

    const question = rawQuestion.trim()
    if (!question) return

    cancelPendingRequest()
    const controller = new AbortController()
    abortControllerRef.current = controller
    const requestEpoch = requestEpochRef.current

    let targetId = activeConversationId
    let historyForRequest = retryHistory

    if (!isRetry) {
      const userMessage = createChatMessage('user', question)
      const existing = conversationsRef.current.find((c) => c.id === targetId)

      historyForRequest = existing
        ? existing.messages.slice(-6).map((m) => ({
            role: m.role,
            text: m.text,
            ...(m.actionMeta ? { action_meta: m.actionMeta } : {}),
          }))
        : []

      if (!existing) {
        const newConv = {
          ...createConversation(generateConversationTitle(question)),
          messages: [userMessage],
        }
        targetId = newConv.id
        commitAndPersist([newConv, ...conversationsRef.current], targetId)
      } else {
        const updated = conversationsRef.current.map((conv) => {
          if (conv.id !== targetId) return conv
          const nextMessages = [...conv.messages, userMessage]
          return {
            ...conv,
            title:
              conv.messages.length === 0
                ? generateConversationTitle(question)
                : conv.title,
            updatedAt: userMessage.timestamp,
            messages: nextMessages,
          }
        })
        commitAndPersist(updated, targetId)
      }

      setInputValue('')
    }

    setLoading(true)

    try {
      const data = await askBrewBuddy(question, {
        history: historyForRequest,
        signal: controller.signal,
      })

      if (requestEpochRef.current !== requestEpoch) return
      if (!conversationsRef.current.some((c) => c.id === targetId)) return

      const assistantMessage = createChatMessage(
        'assistant',
        data.answer,
        {
          input_tokens: data.input_tokens,
          output_tokens: data.output_tokens,
          latency_s: data.latency_s,
          route: data.route,
          retrieved_ids: data.retrieved_ids,
          cache_hit: data.cache_hit,
        },
        data.action_meta ?? null,
      )

      const updated = conversationsRef.current.map((conv) => {
        if (conv.id !== targetId) return conv
        return {
          ...conv,
          updatedAt: assistantMessage.timestamp,
          messages: [...conv.messages, assistantMessage],
        }
      })

      commitAndPersist(updated, targetId)
    } catch (err) {
      if (err?.name === 'AbortError') return
      if (requestEpochRef.current !== requestEpoch) return
      if (!conversationsRef.current.some((c) => c.id === targetId)) return

      setErrorState({
        message:
          err?.message ||
          'Unable to get a response from Brew Buddy. Please try again.',
        failedQuestion: question,
        failedHistory: historyForRequest,
      })
    } finally {
      if (requestEpochRef.current === requestEpoch) {
        setLoading(false)
      }
    }
  }

  function handleNewConversation() {
    cancelPendingRequest()
    setInputValue('')
    setMobileDrawerOpen(false)
    if (activeConversationId !== null) {
      commitAndPersist(conversationsRef.current, null)
    }
  }

  function handleSelectConversation(id) {
    setMobileDrawerOpen(false)
    if (id === activeConversationId) return
    cancelPendingRequest()
    setInputValue('')
    commitAndPersist(conversationsRef.current, id)
  }

  function handleRenameConversation(id, newTitle) {
    const updated = conversationsRef.current.map((conv) =>
      conv.id === id ? { ...conv, title: newTitle } : conv,
    )
    commitAndPersist(updated, activeConversationId)
  }

  function handleDeleteConversation(id) {
    if (id === activeConversationId) {
      cancelPendingRequest()
    }
    const remaining = conversationsRef.current.filter((c) => c.id !== id)
    const nextDrafts = { ...supportDraftsRef.current }
    const prefix = `${id}:`
    for (const key of Object.keys(nextDrafts)) {
      if (key.startsWith(prefix)) {
        delete nextDrafts[key]
      }
    }
    const nextActive =
      id === activeConversationId ? remaining[0]?.id ?? null : activeConversationId
    commitAndPersist(remaining, nextActive, nextDrafts)
  }

  function handleClearAll() {
    cancelPendingRequest()
    setInputValue('')
    setMobileDrawerOpen(false)
    commitAndPersist([], null, {})
  }

  function handleSupportDraftChange(conversationId, messageId, nextValue) {
    const key = `${conversationId}:${messageId}`
    const nextDrafts = {
      ...supportDraftsRef.current,
      [key]: nextValue,
    }
    commitAndPersist(conversationsRef.current, activeConversationId, nextDrafts)
  }

  function handleRetry() {
    if (!errorState?.failedQuestion || loading) return
    submitQuestion(errorState.failedQuestion, {
      isRetry: true,
      retryHistory: errorState.failedHistory,
    })
  }

  return (
    <div className="flex min-h-0 flex-1 overflow-hidden bg-cream">
      {/* Desktop collapsible sidebar */}
      {desktopSidebarOpen && (
        <div className="hidden h-full w-[256px] shrink-0 lg:block">
          <ConversationHistoryPanel
            conversations={conversations}
            activeConversationId={activeConversationId}
            onNewChat={handleNewConversation}
            onSelectConversation={handleSelectConversation}
            onRenameConversation={handleRenameConversation}
            onDeleteConversation={handleDeleteConversation}
            onClearAll={handleClearAll}
            onCloseSidebar={() => setDesktopSidebarOpen(false)}
            disabled={loading}
          />
        </div>
      )}

      {/* Mobile slide-over history drawer */}
      {mobileDrawerOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-espresso-deep/55"
            aria-hidden="true"
            onClick={() => setMobileDrawerOpen(false)}
          />
          <div
            ref={mobileDrawerRef}
            id="mobile-chat-drawer"
            role="dialog"
            aria-modal="true"
            aria-label="Conversation history"
            className="relative z-10 h-full w-72 max-w-[85vw] shadow-elevated"
          >
            <ConversationHistoryPanel
              conversations={conversations}
              activeConversationId={activeConversationId}
              onNewChat={handleNewConversation}
              onSelectConversation={handleSelectConversation}
              onRenameConversation={handleRenameConversation}
              onDeleteConversation={handleDeleteConversation}
              onClearAll={handleClearAll}
              onCloseSidebar={() => setMobileDrawerOpen(false)}
              isMobileDrawer
              closeButtonRef={mobileCloseBtnRef}
              disabled={loading}
            />
          </div>
        </div>
      )}

      {/* Main chat workspace */}
      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        {/* Compact chat header */}
        <header className="flex shrink-0 items-center justify-between gap-3 border-b border-border bg-cream/95 px-4 py-2 sm:px-6">
          <div className="flex min-w-0 items-center gap-2.5">
            {/* Mobile history toggle */}
            <button
              ref={mobileToggleBtnRef}
              type="button"
              onClick={() => setMobileDrawerOpen(true)}
              aria-expanded={mobileDrawerOpen}
              aria-controls="mobile-chat-drawer"
              aria-label="Open conversation history"
              title="Open conversation history"
              className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-md text-espresso hover:bg-cream-muted lg:hidden"
            >
              <PanelLeftOpen className="h-4 w-4" aria-hidden="true" />
            </button>

            {/* Desktop reopen sidebar toggle when collapsed */}
            {!desktopSidebarOpen && (
              <button
                type="button"
                onClick={() => setDesktopSidebarOpen(true)}
                aria-label="Open conversation history"
                title="Open conversation history"
                className="hidden h-8 w-8 shrink-0 items-center justify-center rounded-md text-espresso hover:bg-cream-muted lg:inline-flex"
              >
                <PanelLeftOpen className="h-4 w-4" aria-hidden="true" />
              </button>
            )}

            <div
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-espresso text-cream"
              aria-hidden="true"
            >
              <Coffee className="h-4 w-4" />
            </div>

            <div className="min-w-0">
              <h1 className="truncate text-sm font-semibold text-espresso sm:text-base">
                Brew Buddy
              </h1>
              <p className="truncate text-[11px] text-ink-muted">
                AI coffee companion
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleNewConversation}
            disabled={activeMessages.length === 0 && !loading && !errorState}
            aria-label="New chat"
            title="New chat"
            className={`${
              desktopSidebarOpen ? 'inline-flex lg:hidden' : 'inline-flex'
            } h-8 w-8 shrink-0 items-center justify-center rounded-md text-espresso transition-colors hover:bg-cream-muted disabled:cursor-not-allowed disabled:opacity-40`}
          >
            <SquarePen className="h-4 w-4" aria-hidden="true" />
          </button>
        </header>

        {/* Storage warning banner if applicable */}
        {storageWarning && (
          <div
            role="status"
            className="flex shrink-0 items-start gap-2 border-b border-amber-300 bg-amber-50 px-4 py-2 text-xs text-amber-950 sm:px-6"
          >
            <AlertTriangle
              className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-800"
              aria-hidden="true"
            />
            <span>{storageWarning}</span>
          </div>
        )}

        {/* Independently scrollable conversation area */}
        <div
          aria-label="Conversation messages"
          className="thin-scrollbar min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 py-4 sm:px-6 sm:py-5"
        >
          <div className="mx-auto w-full max-w-[800px]">
            {activeMessages.length === 0 ? (
              <div className="mx-auto flex max-w-xl flex-col items-center justify-center py-6 text-center sm:py-12">
                <div
                  className="flex h-12 w-12 items-center justify-center rounded-full bg-espresso text-cream"
                  aria-hidden="true"
                >
                  <Coffee className="h-6 w-6" />
                </div>
                <h2 className="font-display mt-4 text-2xl font-semibold tracking-tight text-espresso sm:text-3xl">
                  Good coffee starts with a conversation.
                </h2>
                <p className="mt-2.5 max-w-md text-sm leading-relaxed text-ink-muted">
                  Ask Brew Buddy about cold brew ratios, storage guidelines,
                  product details, caffeine, or order guidance.
                </p>

                <div className="mt-6 w-full">
                  <PromptChips
                    onSelect={(question) => submitQuestion(question)}
                    disabled={loading}
                  />
                </div>
              </div>
            ) : (
              <div className="space-y-4 pb-3">
                {(() => {
                  const lastAssistantIdx = activeMessages.reduce(
                    (acc, m, idx) => (m.role === 'assistant' ? idx : acc),
                    -1,
                  )
                  return activeMessages.map((msg, idx) => (
                    <ChatMessage
                      key={msg.id}
                      message={msg}
                      isLatestAssistantMessage={idx === lastAssistantIdx}
                      actionsDisabled={loading}
                      onQuickReply={(text) => submitQuestion(text)}
                      supportDraft={
                        activeConversationId
                          ? supportDrafts[`${activeConversationId}:${msg.id}`]
                          : undefined
                      }
                      onSupportDraftChange={(val) => {
                        if (activeConversationId) {
                          handleSupportDraftChange(
                            activeConversationId,
                            msg.id,
                            val,
                          )
                        }
                      }}
                    />
                  ))
                })()}
              </div>
            )}

            {loading && (
              <div
                role="status"
                aria-live="polite"
                className="flex items-center gap-3 pb-4"
              >
                <div
                  className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-espresso text-cream"
                  aria-hidden="true"
                >
                  <Coffee className="h-3.5 w-3.5" />
                </div>
                <div className="inline-flex items-center gap-2 text-sm text-ink-muted">
                  <Loader2
                    className="h-4 w-4 animate-spin text-coffee"
                    aria-hidden="true"
                  />
                  <span>Brew Buddy is thinking...</span>
                </div>
              </div>
            )}

            {errorState && (
              <div className="pb-4">
                <ErrorBanner
                  title="Could not reach Brew Buddy"
                  message={errorState.message}
                  onRetry={handleRetry}
                  retryLabel="Retry question"
                />
              </div>
            )}

            <div ref={bottomRef} />
          </div>
        </div>

        {/* Anchored bottom composer */}
        <div className="shrink-0 border-t border-border/70 bg-cream px-4 py-3 sm:px-6">
          <div className="mx-auto w-full max-w-[800px]">
            <ChatComposer
              value={inputValue}
              onChange={setInputValue}
              onSubmit={(question) => submitQuestion(question)}
              loading={loading}
            />
            <p className="mt-2 text-center text-[11px] text-ink-muted">
              Brew Buddy provides coffee guidance, not medical advice.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
