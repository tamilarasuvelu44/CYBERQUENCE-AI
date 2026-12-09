import { ArrowRight, FileSearch, ImageIcon, Link2 } from 'lucide-react'
import { SectionHeading } from './section-heading'

const modes = [
  { icon: Link2, label: 'URL', detail: 'Submit an address for the URL analysis service.' },
  { icon: FileSearch, label: 'Text', detail: 'Submit a message to inspect its phishing indicators.' },
  { icon: ImageIcon, label: 'Screenshot', detail: 'Upload an image for OCR and screenshot analysis.' },
]

export function CoreTechnology() {
  return (
    <section id="technology" className="scroll-mt-24 px-6 py-28 md:py-36">
      <div className="mx-auto grid max-w-7xl gap-12 lg:grid-cols-[0.9fr_1.1fr] lg:items-start">
        <SectionHeading
          align="left"
          title="The interface routes to your existing analysis services."
          description="The Next.js client calls the current FastAPI endpoints. URL, text and screenshot requests keep their existing contracts and return separate results."
        />
        <div>
          <div className="mb-8 grid gap-3 sm:grid-cols-[1fr_auto_1fr_auto_1.2fr] sm:items-center">
            <div className="rounded-lg border border-border bg-surface px-4 py-4 text-center text-sm font-semibold">Next.js interface</div>
            <ArrowRight className="mx-auto size-4 rotate-90 text-primary sm:rotate-0" aria-hidden="true" />
            <div className="rounded-lg border border-border bg-surface px-4 py-4 text-center text-sm font-semibold">FastAPI · /api</div>
            <ArrowRight className="mx-auto size-4 rotate-90 text-primary sm:rotate-0" aria-hidden="true" />
            <div className="rounded-lg border border-primary/30 bg-primary/5 px-4 py-4 text-center text-sm font-semibold">Existing analysis services</div>
          </div>
          <div className="border-y border-border">
            {modes.map(({ icon: Icon, label, detail }) => (
              <div key={label} className="grid grid-cols-[48px_1fr] items-center gap-5 border-b border-border py-5 last:border-b-0 sm:grid-cols-[64px_120px_1fr]">
                <span className="flex size-11 items-center justify-center rounded-lg border border-primary/25 bg-primary/5">
                  <Icon className="size-5 text-primary" aria-hidden="true" />
                </span>
                <h3 className="font-display text-lg font-semibold">{label}</h3>
                <p className="col-start-2 text-sm leading-relaxed text-muted-foreground sm:col-start-3">{detail}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}
