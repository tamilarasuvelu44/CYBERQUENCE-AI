import { Logo } from './logo'
import Link from 'next/link'

const columns = [
  { title: 'Analyze', links: [{ label: 'Scanner', href: '/scan' }, { label: 'Scan history', href: '/history' }, { label: 'Threat intelligence', href: '/threat-intelligence' }] },
  { title: 'Workspace', links: [{ label: 'Security console', href: '/dashboard' }, { label: 'Model performance', href: '/models' }, { label: 'Settings', href: '/settings' }] },
  { title: 'Information', links: [{ label: 'Privacy', href: '/privacy' }, { label: 'Sign in', href: '/login' }] },
]

export function SiteFooter() {
  return (
    <footer className="border-t border-border px-6 pt-16 pb-10">
      <div className="mx-auto flex max-w-7xl flex-col gap-14">
        <div className="grid gap-12 md:grid-cols-[1.5fr_repeat(3,1fr)]">
          <div className="flex flex-col gap-4">
            <Logo />
            <p className="max-w-xs text-sm leading-relaxed text-muted-foreground">
              Analyze suspicious URLs, messages and screenshots with the existing scan services.
            </p>
          </div>
          {columns.map((col) => (
            <nav key={col.title} aria-label={col.title} className="flex flex-col gap-4">
              <h3 className="font-mono text-xs uppercase tracking-[0.2em] text-foreground/70">{col.title}</h3>
              <ul className="flex flex-col gap-3">
                {col.links.map((link) => (
                  <li key={link.href}>
                    <Link href={link.href} className="text-sm text-muted-foreground transition-colors hover:text-primary">
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          ))}
        </div>
        <div className="flex flex-col items-start justify-between gap-4 border-t border-border pt-8 text-xs text-muted-foreground md:flex-row md:items-center">
          <p>© {new Date().getFullYear()} CYBERQUENCE AI</p>
          <p>Think Ahead. Detect Threats. Secure Everything.</p>
        </div>
      </div>
    </footer>
  )
}
