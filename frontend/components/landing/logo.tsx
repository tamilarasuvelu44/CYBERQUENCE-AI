import { ShieldHalf } from 'lucide-react'
import Link from 'next/link'

export function Logo() {
  return (
    <Link href="/" className="flex items-center gap-3" aria-label="CYBERQUENCE AI home">
      <span className="flex size-9 items-center justify-center rounded-lg bg-primary">
        <ShieldHalf className="size-5 text-primary-foreground" aria-hidden="true" />
      </span>
      <span className="whitespace-nowrap font-display text-base font-semibold tracking-wide text-foreground sm:text-lg">
        CYBERQUENCE<span className="text-primary"> AI</span>
      </span>
    </Link>
  )
}
