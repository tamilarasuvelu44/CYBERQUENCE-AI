import { cn } from '@/lib/utils'

export function SectionHeading({
  title,
  description,
  align = 'center',
}: {
  title: string
  description?: string
  align?: 'center' | 'left'
}) {
  return (
    <div className={cn('flex max-w-2xl flex-col gap-4', align === 'center' && 'mx-auto items-center text-center')}>
      <h2 className="font-display text-3xl font-semibold leading-tight tracking-tight text-balance md:text-5xl">
        {title}
      </h2>
      {description && (
        <p className="text-base leading-relaxed text-muted-foreground text-pretty md:text-lg">{description}</p>
      )}
    </div>
  )
}
