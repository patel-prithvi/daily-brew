import { AlertCircle, Check, Copy } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import Button from './Button'

export default function CopyButton({
  text,
  label = 'Copy',
  copiedLabel = 'Copied',
  failedLabel = 'Copy failed',
  variant = 'outline',
  size = 'sm',
  className = '',
}) {
  const [status, setStatus] = useState('idle') // 'idle' | 'copied' | 'failed'
  const timerRef = useRef(null)

  useEffect(() => {
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [])

  async function handleCopy() {
    if (timerRef.current) clearTimeout(timerRef.current)

    try {
      if (!navigator?.clipboard?.writeText) {
        throw new Error('Clipboard API unavailable')
      }
      await navigator.clipboard.writeText(text ?? '')
      setStatus('copied')
    } catch {
      setStatus('failed')
    }

    timerRef.current = setTimeout(() => {
      setStatus('idle')
    }, 2000)
  }

  const displayText =
    status === 'copied'
      ? copiedLabel
      : status === 'failed'
        ? failedLabel
        : label

  const Icon =
    status === 'copied' ? Check : status === 'failed' ? AlertCircle : Copy

  return (
    <Button
      variant={variant}
      size={size}
      onClick={handleCopy}
      disabled={!text}
      aria-label={displayText}
      className={className}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>{displayText}</span>
      <span className="sr-only" aria-live="polite">
        {status !== 'idle' ? displayText : ''}
      </span>
    </Button>
  )
}
