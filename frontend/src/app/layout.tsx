import { Analytics } from '@vercel/analytics/next'
import type { Metadata, Viewport } from 'next'
import localFont from 'next/font/local'
import './globals.css'
import { Providers } from './providers'

const ibmPlex = localFont({
  src: '../../public/assets/fonts/ibm-plex-sans-latin.woff2',
  variable: '--font-ibm-plex',
  display: 'swap',
})

export const metadata: Metadata = {
  title: 'CYBERQUENCE AI — Think Ahead. Detect Threats.',
  description:
    'Analyze suspicious URLs, messages and screenshots with CYBERQUENCE AI threat detection.',
  icons: {
    icon: '/icon.svg',
  },
}

export const viewport: Viewport = {
  colorScheme: 'dark',
  themeColor: '#080d18',
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    <html lang="en" data-scroll-behavior="smooth" className={`${ibmPlex.variable} bg-background`}>
      <body className="antialiased">
        <Providers>{children}</Providers>
        {process.env.VERCEL === '1' && <Analytics />}
      </body>
    </html>
  )
}
