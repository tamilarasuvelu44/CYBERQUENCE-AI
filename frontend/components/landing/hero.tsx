import Image from 'next/image'
import Link from 'next/link'
import { Sparkles } from 'lucide-react'

export function Hero() {
  return (
    <section className="landing-hero relative isolate overflow-hidden pt-28 pb-16 md:pt-32 lg:min-h-[52rem] lg:pb-24">
      <div aria-hidden="true" className="landing-hero-glow absolute inset-0 -z-20" />

      <div className="pointer-events-none absolute inset-y-0 right-0 -z-10 hidden w-[68%] lg:block">
        <Image
          src="/images/hero-lock.png"
          alt="A luminous padlock above a blue wireframe hand"
          fill
          priority
          sizes="68vw"
          className="landing-hero-art object-cover object-[70%_center]"
        />
      </div>

      <div className="landing-hero-inner mx-auto flex max-w-7xl flex-col gap-8 px-6 lg:pt-24">
        <div className="landing-hero-copy flex max-w-2xl flex-col gap-6">
          <span className="landing-eyebrow inline-flex w-fit items-center gap-2 rounded-full px-4 py-2 text-sm font-medium">
            <Sparkles className="size-4" aria-hidden="true" /> AI Threat Intelligence
          </span>
          <h1 className="animate-rise font-display text-5xl font-medium leading-[1.02] tracking-tight text-balance md:text-6xl xl:text-7xl">
            Defend Your Digital Universe.
          </h1>
          <p className="animate-rise max-w-xl text-lg leading-relaxed text-pretty md:text-xl" style={{ animationDelay: '120ms' }}>
            Intelligence that detects, technology that protects. CYBERQUENCE AI flags phishing URLs, suspicious messages and malicious screenshots before they reach you.
          </p>
          <div className="animate-rise flex flex-wrap gap-4 pt-2" style={{ animationDelay: '220ms' }}>
            <Link href="#about" className="landing-primary-cta flex min-h-12 min-w-48 items-center justify-center rounded-lg px-8 py-4 text-base font-semibold">
              Explore Platform
            </Link>
            <Link href="/dashboard" className="landing-secondary-cta flex min-h-12 min-w-48 items-center justify-center rounded-lg px-8 py-4 text-base font-semibold">
              Launch Console
            </Link>
          </div>
        </div>

        <div className="landing-proof-row flex flex-wrap gap-x-10 gap-y-4" aria-label="Platform capabilities">
          <div><strong>03</strong><span>ways to submit</span><small>URL · message · screenshot</small></div>
          <div><strong>Evidence</strong><span>with every result</span><small>Review what each scan found</small></div>
          <div><strong>Your call</strong><span>at every step</span><small>Decision support, not proof</small></div>
        </div>

        <Image
          src="/images/hero-lock.png"
          alt="A luminous padlock above a blue wireframe hand"
          width={1344}
          height={768}
          className="landing-hero-mobile-art w-full lg:hidden"
        />
      </div>
    </section>
  )
}
