import { Link } from "react-router-dom";

const modules = [
  ["MultiScan AI", "Text, URLs, screenshots, documents and transcripts you choose to submit."],
  ["IdentityGraph", "Checks claimed people, organisations, numbers and domains against evidence."],
  ["ThreatChain", "Links related suspicious events into possible coordinated campaigns."],
  ["Consequence AI", "Estimates financial, identity, privacy and healthcare-communication harm."],
  ["Evidence Engine", "Separates facts from assumptions and shows confidence and uncertainty."],
  ["Safety Action Engine", "Suggests safe next steps: pause, verify independently, report."],
];

export default function Landing() {
  return (
    <div className="mx-auto max-w-6xl px-6">
      <header className="flex items-center justify-between py-6">
        <span className="text-xl font-bold tracking-wide">
          CYBER<span className="text-cyan-glow">QUENCE</span> AI
        </span>
        <nav className="flex gap-3">
          <Link to="/login" className="btn-ghost">Log in</Link>
          <Link to="/register" className="btn-primary">Get started</Link>
        </nav>
      </header>

      <section className="animate-fadeUp py-20 text-center">
        <p className="mb-4 text-sm uppercase tracking-[0.3em] text-cyan-glow">Explainable digital safety</p>
        <h1 className="mx-auto max-w-3xl text-4xl font-extrabold leading-tight sm:text-6xl">
          See the scam <span className="bg-gradient-to-r from-cyan-glow to-violet-glow bg-clip-text text-transparent">chain</span>,
          not just the message.
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-400">
          Analyse what you choose to upload, connect related suspicious events, understand the possible
          consequences, and get clear, evidence-based safe actions. Nothing is monitored without your consent.
        </p>
        <div className="mt-10 flex justify-center gap-4">
          <Link to="/register" className="btn-primary">Create free account</Link>
          <a href="#modules" className="btn-ghost">How it works</a>
        </div>
      </section>

      <section id="modules" className="grid gap-5 pb-20 sm:grid-cols-2 lg:grid-cols-3">
        {modules.map(([title, text]) => (
          <article key={title} className="card transition hover:border-cyan-glow/40">
            <h3 className="mb-2 text-lg font-semibold text-cyan-glow">{title}</h3>
            <p className="text-sm text-slate-400">{text}</p>
          </article>
        ))}
      </section>

      <footer className="border-t border-white/10 py-6 text-center text-xs text-slate-500">
        Research prototype. Not a substitute for official fraud reporting or medical, legal or financial advice.
      </footer>
    </div>
  );
}
