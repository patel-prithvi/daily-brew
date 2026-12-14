import { Globe, Mail, MessageCircle, MessageSquareText } from 'lucide-react'

const CHANNEL_META = {
  whatsapp: { label: 'WhatsApp', icon: MessageCircle },
  email: { label: 'Email', icon: Mail },
  web: { label: 'Web', icon: Globe },
}

export default function ChannelBadge({ channel, className = '' }) {
  const key = typeof channel === 'string' ? channel.trim().toLowerCase() : ''
  const meta = CHANNEL_META[key] || {
    label: channel || 'Unknown',
    icon: MessageSquareText,
  }
  const Icon = meta.icon

  return (
    <span className={`inline-flex items-center gap-1 text-xs text-ink-muted ${className}`.trim()}>
      <Icon className="h-3.5 w-3.5 text-coffee" aria-hidden="true" />
      <span>{meta.label}</span>
    </span>
  )
}
