import { Loader2 } from 'lucide-react'

const VARIANT_CLASSES = {
  primary:
    'bg-espresso text-cream border border-espresso hover:bg-espresso-deep',
  secondary:
    'bg-coffee text-cream border border-coffee hover:bg-coffee-dark',
  outline:
    'bg-surface text-espresso border border-border-strong hover:bg-cream-muted',
  ghost:
    'bg-transparent text-espresso border border-transparent hover:bg-cream-muted',
}

const SIZE_CLASSES = {
  sm: 'min-h-8 px-3 py-1.5 text-xs',
  md: 'min-h-10 px-4 py-2 text-sm',
  lg: 'min-h-11 px-5 py-2.5 text-base',
}

export default function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  type = 'button',
  className = '',
  children,
  ...props
}) {
  const variantClass = VARIANT_CLASSES[variant] || VARIANT_CLASSES.primary
  const sizeClass = SIZE_CLASSES[size] || SIZE_CLASSES.md
  const isDisabled = disabled || loading

  return (
    <button
      type={type}
      disabled={isDisabled}
      aria-busy={loading || undefined}
      className={`btn-base ${variantClass} ${sizeClass} ${className}`.trim()}
      {...props}
    >
      {loading && (
        <Loader2 className="h-4 w-4 shrink-0 animate-spin" aria-hidden="true" />
      )}
      {children}
    </button>
  )
}
