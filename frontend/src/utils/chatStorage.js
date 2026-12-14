export const CHAT_STORAGE_KEY = 'daily-brew:conversations:v1'
export const CHAT_STORAGE_VERSION = 1
export const MAX_CONVERSATIONS = 25
export const MAX_MESSAGES_PER_CONVERSATION = 100
export const MAX_TITLE_LENGTH = 60
export const MAX_STORAGE_BYTES = 1_500_000

function generateId(prefix) {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return `${prefix}-${crypto.randomUUID()}`
  }
  return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
}

/**
 * Derive a short deterministic conversation title from the first user message.
 * @param {string} text
 * @returns {string}
 */
export function generateConversationTitle(text) {
  const collapsed = typeof text === 'string' ? text.replace(/\s+/g, ' ').trim() : ''
  if (!collapsed) return 'New conversation'
  if (collapsed.length <= 50) return collapsed
  return `${collapsed.slice(0, 47).trimEnd()}...`
}

export function createChatMessage(role, text, meta = null, actionMeta = null) {
  return {
    id: generateId('msg'),
    role,
    text: String(text ?? ''),
    timestamp: new Date().toISOString(),
    meta: meta ? sanitizeMeta(meta) : null,
    actionMeta: role === 'assistant' ? sanitizeActionMeta(actionMeta) : null,
  }
}

export function createConversation(title = 'New conversation') {
  const now = new Date().toISOString()
  return {
    id: generateId('conv'),
    title: sanitizeTitle(title),
    createdAt: now,
    updatedAt: now,
    messages: [],
  }
}

function sanitizeTitle(title) {
  const cleaned = typeof title === 'string' ? title.replace(/\s+/g, ' ').trim() : ''
  if (!cleaned) return 'New conversation'
  return cleaned.slice(0, MAX_TITLE_LENGTH)
}

function sanitizeMeta(meta) {
  if (!meta || typeof meta !== 'object') return null
  return {
    input_tokens: typeof meta.input_tokens === 'number' ? meta.input_tokens : 0,
    output_tokens: typeof meta.output_tokens === 'number' ? meta.output_tokens : 0,
    latency_s: typeof meta.latency_s === 'number' ? meta.latency_s : 0,
    route: typeof meta.route === 'string' ? meta.route : '',
    retrieved_ids: Array.isArray(meta.retrieved_ids)
      ? meta.retrieved_ids.filter((id) => typeof id === 'string')
      : [],
    cache_hit: Boolean(meta.cache_hit),
  }
}

function sanitizeActionMeta(raw) {
  if (!raw || typeof raw !== 'object') return null
  const sr =
    raw.support_request && typeof raw.support_request === 'object'
      ? {
          subject:
            typeof raw.support_request.subject === 'string'
              ? raw.support_request.subject
              : 'Daily Brew Support Request',
          issue:
            typeof raw.support_request.issue === 'string'
              ? raw.support_request.issue
              : '',
          draft_message:
            typeof raw.support_request.draft_message === 'string'
              ? raw.support_request.draft_message
              : '',
          is_demo: Boolean(raw.support_request.is_demo),
        }
      : null

  return {
    pending_support_offer: raw.pending_support_offer === true,
    support_accepted: raw.support_accepted === true,
    support_rejected: raw.support_rejected === true,
    support_request: sr,
  }
}

function validateMessage(raw) {
  if (!raw || typeof raw !== 'object') return null
  if (raw.role !== 'user' && raw.role !== 'assistant') return null
  if (typeof raw.text !== 'string' || !raw.text.trim()) return null

  return {
    id: typeof raw.id === 'string' && raw.id.trim() ? raw.id : generateId('msg'),
    role: raw.role,
    text: raw.text,
    timestamp:
      typeof raw.timestamp === 'string' && !Number.isNaN(Date.parse(raw.timestamp))
        ? raw.timestamp
        : new Date().toISOString(),
    meta: raw.role === 'assistant' ? sanitizeMeta(raw.meta) : null,
    actionMeta:
      raw.role === 'assistant' ? sanitizeActionMeta(raw.actionMeta) : null,
  }
}

function validateConversation(raw) {
  if (!raw || typeof raw !== 'object') return null
  if (typeof raw.id !== 'string' || !raw.id.trim()) return null
  if (!Array.isArray(raw.messages)) return null

  const validMessages = raw.messages
    .map(validateMessage)
    .filter(Boolean)
    .slice(-MAX_MESSAGES_PER_CONVERSATION)

  if (validMessages.length === 0) return null

  const createdAt =
    typeof raw.createdAt === 'string' && !Number.isNaN(Date.parse(raw.createdAt))
      ? raw.createdAt
      : validMessages[0].timestamp
  const updatedAt =
    typeof raw.updatedAt === 'string' && !Number.isNaN(Date.parse(raw.updatedAt))
      ? raw.updatedAt
      : validMessages[validMessages.length - 1].timestamp

  return {
    id: raw.id,
    title: sanitizeTitle(raw.title),
    createdAt,
    updatedAt,
    messages: validMessages,
  }
}

export function sortConversationsByRecent(conversations) {
  return [...conversations].sort(
    (a, b) => Date.parse(b.updatedAt) - Date.parse(a.updatedAt),
  )
}

function getStorageHandle() {
  try {
    if (typeof window === 'undefined' || !window.localStorage) {
      return null
    }
    const probeKey = '__daily_brew_storage_probe__'
    window.localStorage.setItem(probeKey, '1')
    window.localStorage.removeItem(probeKey)
    return window.localStorage
  } catch {
    return null
  }
}

/**
 * Load and validate saved conversations from localStorage.
 * @returns {{ conversations: Array, activeConversationId: string | null, warning: string | null }}
 */
export function loadChatState() {
  const storage = getStorageHandle()
  if (!storage) {
    return {
      conversations: [],
      activeConversationId: null,
      warning:
        'Browser storage is unavailable. Conversations will not persist after closing this tab.',
    }
  }

  let rawText
  try {
    rawText = storage.getItem(CHAT_STORAGE_KEY)
  } catch {
    return {
      conversations: [],
      activeConversationId: null,
      warning: 'Unable to read saved conversations from browser storage.',
    }
  }

  if (!rawText) {
    return {
      conversations: [],
      activeConversationId: null,
      supportDrafts: {},
      warning: null,
    }
  }

  let parsed = null
  try {
    parsed = JSON.parse(rawText)
  } catch {
    return {
      conversations: [],
      activeConversationId: null,
      supportDrafts: {},
      warning:
        'Saved conversation data was unreadable and could not be restored.',
    }
  }

  if (!parsed || typeof parsed !== 'object' || parsed.version !== CHAT_STORAGE_VERSION) {
    return {
      conversations: [],
      activeConversationId: null,
      supportDrafts: {},
      warning:
        'Saved conversation data uses an unsupported format and could not be restored.',
    }
  }

  const rawList = Array.isArray(parsed.conversations) ? parsed.conversations : []
  const validated = sortConversationsByRecent(
    rawList.map(validateConversation).filter(Boolean),
  )

  const validConvIds = new Set(validated.map((c) => c.id))
  const rawDrafts =
    parsed.supportDrafts && typeof parsed.supportDrafts === 'object'
      ? parsed.supportDrafts
      : {}
  const supportDrafts = {}
  for (const [key, val] of Object.entries(rawDrafts)) {
    const convId = key.split(':')[0]
    if (typeof val === 'string' && validConvIds.has(convId)) {
      supportDrafts[key] = val
    }
  }

  const activeExists =
    typeof parsed.activeConversationId === 'string' &&
    validated.some((c) => c.id === parsed.activeConversationId)

  return {
    conversations: validated,
    activeConversationId: activeExists
      ? parsed.activeConversationId
      : validated[0]?.id ?? null,
    supportDrafts,
    warning: null,
  }
}

/**
 * Persist non-empty conversations and activeConversationId to localStorage.
 * Never silently deletes existing conversations to make room.
 * @returns {{ ok: boolean, warning: string | null }}
 */
export function saveChatState({
  conversations,
  activeConversationId,
  supportDrafts = {},
}) {
  const storage = getStorageHandle()
  if (!storage) {
    return {
      ok: false,
      warning:
        'Browser storage is unavailable. Changes cannot be saved locally.',
    }
  }

  const nonEmpty = sortConversationsByRecent(
    (conversations || []).filter(
      (c) => Array.isArray(c.messages) && c.messages.length > 0,
    ),
  )

  if (nonEmpty.length > MAX_CONVERSATIONS) {
    return {
      ok: false,
      warning: `Conversation limit reached (${MAX_CONVERSATIONS} saved chats). Delete an older conversation to save new ones.`,
    }
  }

  const trimmedMessages = nonEmpty.map((conv) => ({
    ...conv,
    title: sanitizeTitle(conv.title),
    messages: conv.messages.slice(-MAX_MESSAGES_PER_CONVERSATION),
  }))

  const validConvIds = new Set(trimmedMessages.map((c) => c.id))
  const sanitizedDrafts = {}
  if (supportDrafts && typeof supportDrafts === 'object') {
    for (const [key, val] of Object.entries(supportDrafts)) {
      const convId = key.split(':')[0]
      if (typeof val === 'string' && validConvIds.has(convId)) {
        sanitizedDrafts[key] = val
      }
    }
  }

  const validActiveId =
    activeConversationId &&
    trimmedMessages.some((c) => c.id === activeConversationId)
      ? activeConversationId
      : null

  const payload = JSON.stringify({
    version: CHAT_STORAGE_VERSION,
    activeConversationId: validActiveId,
    conversations: trimmedMessages,
    supportDrafts: sanitizedDrafts,
  })

  if (payload.length > MAX_STORAGE_BYTES) {
    return {
      ok: false,
      warning:
        'Browser storage limit reached for Brew Buddy history. Delete older conversations to continue saving.',
    }
  }

  try {
    storage.setItem(CHAT_STORAGE_KEY, payload)
    return { ok: true, warning: null }
  } catch {
    return {
      ok: false,
      warning:
        'Browser storage quota exceeded. New messages may not be saved after refresh.',
    }
  }
}
