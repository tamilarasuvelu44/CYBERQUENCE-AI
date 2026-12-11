import { Logo } from './logo'
import Link from 'next/link'

const links = [
  { label: 'Home', href: '#home' },
  { label: 'About', href: '#about' },
  { label: 'Features', href: '#features' },
  { label: 'Technology', href: '#technology' },
  { label: 'Contact', href: '#contact' },
]

export function SiteNav() {
  return (
    <header className="landing-header fixed inset-x-0 top-0 z-50 px-6 py-4">
      <nav aria-label="Primary" className="landing-nav mx-auto flex max-w-7xl items-center justify-between gap-6">
        <Logo />
        <ul className="landing-nav-links hidden items-center gap-2 rounded-xl border px-3 py-2 lg:flex">
          {links.map((link) => (
            <li key={link.href}>
              <a href={link.href} className="block rounded-md px-4 py-1.5 text-sm transition-colors">
                {link.label}
              </a>
            </li>
          ))}
        </ul>
        <Link href="/dashboard" className="landing-nav-cta whitespace-nowrap rounded-lg px-4 py-2.5 text-sm font-semibold sm:px-6">
          Launch Console
        </Link>
      </nav>
    </header>
  )
}
