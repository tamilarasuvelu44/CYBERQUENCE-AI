import { SiteNav } from '@/components/landing/site-nav'
import { Hero } from '@/components/landing/hero'
import { Capabilities } from '@/components/landing/capabilities'
import { CoreTechnology } from '@/components/landing/core-technology'
import { HowItWorks } from '@/components/landing/how-it-works'
import { GlobalSecurity } from '@/components/landing/global-security'
import { FinalCta } from '@/components/landing/final-cta'
import { SiteFooter } from '@/components/landing/site-footer'

export default function Page() {
  return (
    <div className="landing-shell" id="home">
      <SiteNav />
      <main>
        <Hero />
        <Capabilities />
        <CoreTechnology />
        <HowItWorks />
        <GlobalSecurity />
        <FinalCta />
      </main>
      <SiteFooter />
    </div>
  )
}
