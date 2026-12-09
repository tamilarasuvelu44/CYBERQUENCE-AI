import { Logo } from './logo'
import Link from 'next/link'

const links = [
  { label: 'About', href: '#about' },
  { label: 'Features', href: '#features' },
  { label: 'How it works', href: '#workflow' },
]

export function SiteNav() {
  return (
    <header className="fixed inset-x-0 top-0 z-50 bg-background/70 px-6 py-5 backdrop-blur-md">
      <nav aria-label="Primary" className="mx-auto flex max-w-7xl items-center justify-between gap-6">
        <Logo />
        <ul className="hidden items-center gap-2 rounded-lg border border-border bg-surface/80 px-3 py-2 lg:flex">
          {links.map((link) => (
            <li key={link.href}>
              <a
                href={link.href}
                className="block rounded-md px-4 py-1.5 text-sm text-foreground/80 transition-colors hover:bg-foreground/5 hover:text-foreground"
              >
                {link.label}
              </a>
            </li>
          ))}
          <li>
            <Link href="/dashboard" className="block rounded-md px-4 py-1.5 text-sm text-foreground/80 transition-colors hover:bg-foreground/5 hover:text-foreground">
              Security Console
            </Link>
          </li>
        </ul>
        <Link
          href="/scan"
          className="whitespace-nowrap rounded-md bg-primary px-3 py-2.5 text-xs font-semibold text-primary-foreground transition-colors hover:bg-primary/85 sm:px-5 sm:text-sm"
        >
          Launch Scanner
        </Link>
      </nav>
    </header>
  )
}
