import Link from 'next/link'

export function Logo() {
  return (
    <Link href="/" className="landing-brand flex items-center gap-3" aria-label="CYBERQUENCE AI home">
      <span className="landing-brand-mark flex size-9 items-center justify-center" aria-hidden="true">
        <svg viewBox="0 0 40 40" fill="none">
          <path d="M20 2.8 35.4 11v17.7L20 37.2 4.6 28.7V11L20 2.8Z" />
          <path d="M27.5 13.2c-4.2-4.1-10.8-4-14.9.2-4 4.1-4 10.7.1 14.8M24.2 16.5a5.8 5.8 0 0 0-8.3 8.1M20 11.2a8.8 8.8 0 0 0-6.2 15.1M29 18.7a9.3 9.3 0 0 1-9.2 11.1" />
          <path d="M20 16.9a3.1 3.1 0 0 0-2.2 5.3" />
        </svg>
      </span>
      <span className="whitespace-nowrap font-display text-base font-semibold tracking-wide text-foreground sm:text-lg">
        CYBERQUENCE<span className="landing-brand-accent"> AI</span>
      </span>
    </Link>
  )
}
