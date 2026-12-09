import Link from 'next/link'
import { ImageIcon, Link2, MessageSquareText, ScanEye } from 'lucide-react'

const items = [
  { icon: Link2, label: 'URL analysis', detail: 'Review classification and returned risk indicators.', href: '/scan' },
  { icon: MessageSquareText, label: 'Text analysis', detail: 'Check suspicious message content for phishing signals.', href: '/scan' },
  { icon: ScanEye, label: 'Screenshot analysis', detail: 'Extract screenshot text through the existing OCR workflow.', href: '/scan' },
  { icon: ImageIcon, label: 'Multi-scan workspace', detail: 'Run supported checks independently in one workspace.', href: '/scan' },
]

export function Capabilities() {
  return (
    <section id="about" aria-label="Capabilities" className="scroll-mt-24 px-6">
      <div className="glass mx-auto grid max-w-7xl rounded-2xl md:grid-cols-2 xl:grid-cols-4">
        {items.map(({ icon: Icon, label, detail, href }, i) => (
          <Link
            key={label}
            href={href}
            className={`group flex min-h-28 items-center gap-4 px-6 py-6 transition-colors hover:bg-foreground/5 md:px-8 ${i > 0 ? 'border-t border-border md:border-t-0 md:border-l' : ''} ${i === 2 ? 'xl:border-l' : ''}`}
          >
            <Icon className="size-6 shrink-0 text-primary" aria-hidden="true" />
            <div className="flex flex-col">
              <span className="font-display text-base font-semibold group-hover:text-primary">{label}</span>
              <span className="text-sm text-muted-foreground">{detail}</span>
            </div>
          </Link>
        ))}
      </div>
    </section>
  )
}
