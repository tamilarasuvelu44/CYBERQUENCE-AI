import Image from 'next/image'
import Link from 'next/link'

export function Hero() {
  return (
    <section className="relative isolate overflow-hidden pt-28 pb-16 md:pt-32 lg:min-h-[52rem] lg:pb-24">
      <div
        aria-hidden="true"
        className="absolute inset-0 -z-20 bg-[radial-gradient(ellipse_45%_40%_at_100%_0%,color-mix(in_oklab,var(--primary)_17%,transparent),transparent_70%),radial-gradient(ellipse_50%_45%_at_0%_100%,color-mix(in_oklab,var(--accent)_14%,transparent),transparent_70%)]"
      />

      <div className="pointer-events-none absolute inset-y-0 right-0 -z-10 hidden w-[68%] lg:block">
        <Image
          src="/images/hero-lock.png"
          alt="A luminous padlock above a blue wireframe hand"
          fill
          priority
          loading="eager"
          sizes="68vw"
          className="object-cover object-[70%_center] [mask-image:linear-gradient(to_right,transparent,black_30%)]"
        />
      </div>

      <div className="mx-auto flex max-w-7xl flex-col gap-10 px-6 lg:pt-24">
        <div className="flex max-w-2xl flex-col gap-7">
          <h1
            className="animate-rise font-display text-5xl font-medium leading-[1.08] tracking-tight text-balance md:text-6xl xl:text-7xl"
            style={{ animationDelay: '0ms' }}
          >
            Your Digital World. Protected by Intelligence.
          </h1>
          <p
            className="animate-rise max-w-xl text-lg leading-relaxed text-foreground/85 text-pretty md:text-xl"
            style={{ animationDelay: '140ms' }}
          >
            Examine suspicious URLs, messages and screenshots with the existing CYBERQUENCE AI analysis services.
            Review the evidence each scan returns before deciding what to do next.
          </p>
          <div className="animate-rise flex flex-wrap gap-4 pt-2" style={{ animationDelay: '260ms' }}>
            <Link
              href="/scan"
              className="flex min-h-12 min-w-48 items-center justify-center rounded-md bg-primary px-8 py-4 text-base font-semibold text-primary-foreground transition-colors hover:bg-primary/85"
            >
              Launch Scanner
            </Link>
            <a
              href="#about"
              className="flex min-h-12 min-w-48 items-center justify-center rounded-md border border-border px-8 py-4 text-base font-medium transition-colors hover:border-primary/50 hover:bg-foreground/5"
            >
              Explore Capabilities
            </a>
          </div>
        </div>

        <Image
          src="/images/hero-lock.png"
          alt="A luminous padlock above a blue wireframe hand"
          width={1344}
          height={768}
          loading="eager"
          className="w-full lg:hidden"
        />
      </div>
    </section>
  )
}
