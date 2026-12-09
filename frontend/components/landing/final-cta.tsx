import { ArrowRight } from 'lucide-react'
import Link from 'next/link'

export function FinalCta() {
  return (
    <section id="contact" className="scroll-mt-24 px-6 pb-28">
      <div className="relative mx-auto flex max-w-7xl flex-col items-center gap-8 overflow-hidden rounded-3xl border border-primary/25 bg-surface px-6 py-20 text-center md:py-28">
        <div
          aria-hidden="true"
          className="absolute inset-0 -z-0 bg-[radial-gradient(ellipse_60%_80%_at_50%_120%,color-mix(in_oklab,var(--primary)_28%,transparent),transparent_70%),radial-gradient(ellipse_40%_60%_at_50%_-20%,color-mix(in_oklab,var(--amber)_22%,transparent),transparent_70%)]"
        />
        <h2 className="relative max-w-4xl font-display text-4xl font-semibold leading-tight tracking-tight text-balance md:text-6xl">
          Put a suspicious URL, message or screenshot under review.
        </h2>
        <p className="relative max-w-xl leading-relaxed text-muted-foreground">
          Run an existing scan and inspect the analysis returned by CYBERQUENCE AI.
        </p>
        <Link
          href="/scan"
          className="group relative flex min-h-12 items-center gap-2 rounded-md bg-primary px-8 py-4 text-base font-semibold text-primary-foreground transition-colors hover:bg-primary/85"
        >
          Launch Scanner
          <ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
        </Link>
      </div>
    </section>
  )
}
