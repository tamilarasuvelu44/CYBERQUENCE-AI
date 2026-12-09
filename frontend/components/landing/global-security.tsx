import { FileImage, Link2, MessageSquareText } from 'lucide-react'
import { SectionHeading } from './section-heading'

const evidence = [
  { icon: Link2, name: 'URL', detail: 'Address and URL scan result' },
  { icon: MessageSquareText, name: 'Text', detail: 'Submitted message and analysis result' },
  { icon: FileImage, name: 'Screenshot', detail: 'Uploaded image and OCR-related analysis' },
]

export function GlobalSecurity() {
  return (
    <section id="features" className="scroll-mt-24 px-6 py-28 md:py-36">
      <div className="mx-auto grid max-w-7xl items-center gap-14 lg:grid-cols-[0.9fr_1.1fr]">
        <div className="flex flex-col gap-8">
          <SectionHeading
            align="left"
            title="Keep the source of each result clear."
            description="A scan reports what its analysis service found in the material you submitted. Review each result on its own; decisions about blocking, reporting or remediation remain yours."
          />
        </div>
        <div className="border-y border-border">
          {evidence.map(({ icon: Icon, name, detail }) => (
            <div key={name} className="flex items-center gap-5 border-b border-border py-6 last:border-b-0">
              <span className="flex size-12 shrink-0 items-center justify-center rounded-lg border border-primary/25 bg-primary/5">
                <Icon className="size-5 text-primary" aria-hidden="true" />
              </span>
              <div>
                <h3 className="font-display font-semibold">{name}</h3>
                <p className="mt-1 text-sm text-muted-foreground">{detail}</p>
              </div>
              <span className="ml-auto hidden text-xs text-muted-foreground sm:block">Separate result</span>
            </div>
          ))}
          <div className="px-1 py-5 text-sm text-muted-foreground">
            History retention can be managed from your account settings.
          </div>
        </div>
      </div>
    </section>
  )
}
