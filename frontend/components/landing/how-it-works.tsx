import { ClipboardCheck, FileSearch, ScanSearch, Upload } from 'lucide-react'
import { SectionHeading } from './section-heading'

const steps = [
  { icon: Upload, title: 'Submit', body: 'Enter a URL, paste a message or choose a screenshot.' },
  { icon: ScanSearch, title: 'Analyze', body: 'The matching existing service processes the submitted content.' },
  { icon: FileSearch, title: 'Review', body: 'Read the classification and evidence returned for that scan.' },
  { icon: ClipboardCheck, title: 'Keep a record', body: 'Saved scans appear in history when history saving is enabled.' },
]

export function HowItWorks() {
  return (
    <section id="workflow" className="relative scroll-mt-24 px-6 py-28 md:py-36">
      <div
        aria-hidden="true"
        className="absolute inset-x-0 top-0 -z-10 h-full bg-gradient-to-b from-transparent via-surface/60 to-transparent"
      />
      <div className="mx-auto flex max-w-7xl flex-col gap-16">
        <SectionHeading
          title="From submitted evidence to a reviewable result."
        />
        <ol className="relative grid gap-6 md:grid-cols-4">
          <div aria-hidden="true" className="absolute top-10 right-[12.5%] left-[12.5%] hidden h-px bg-border md:block" />
          {steps.map(({ icon: Icon, title, body }, index) => (
            <li key={title} className="relative flex flex-col items-center gap-5 text-center">
              <span className="relative flex size-20 items-center justify-center rounded-full border border-primary/40 bg-background">
                <Icon className="size-7 text-primary" aria-hidden="true" />
              </span>
              <div className="flex w-full flex-1 flex-col gap-2 px-3">
                <span className="font-mono text-xs text-primary">STEP {index + 1}</span>
                <h3 className="font-display text-lg font-semibold">{title}</h3>
                <p className="text-sm leading-relaxed text-muted-foreground">{body}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  )
}
