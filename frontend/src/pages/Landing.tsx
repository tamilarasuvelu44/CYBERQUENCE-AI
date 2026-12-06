import { Link } from "react-router-dom";
import CyberquenceHero3D from "../components/CyberquenceHero3D";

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
        <Link to="/" className="text-xl font-bold tracking-wide">
          CYBER<span className="text-cyan-glow">QUENCE</span> AI
        </Link>
        <nav className="flex gap-3">
          <Link to="/login" className="btn-ghost">Log in</Link>
          <Link to="/register" className="btn-primary">Get started</Link>
        </nav>
      </header>

      <CyberquenceHero3D />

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
