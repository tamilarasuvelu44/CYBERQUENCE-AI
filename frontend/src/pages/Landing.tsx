import { Link } from "react-router-dom";

const modules = [
  ["URL Intelligence", "Inspect links and phishing indicators without opening the destination.", "01"],
  ["Text Analysis", "Analyze messages, emails and transcripts for suspicious language and context.", "02"],
  ["Multimodal Evidence", "Extract text from screenshots, documents, PDFs and audio before analysis.", "03"],
];

export default function Landing() {
  return (
    <div className="landing-shell">
      <header className="landing-nav">
        <Link to="/" className="brand-mark" aria-label="CYBERQUENCE AI home">
          <span className="brand-glyph" aria-hidden="true"><i /><i /><i /></span>
          <span>CYBER<span>QUENCE</span> AI</span>
        </Link>
        <nav aria-label="Landing navigation">
          <a href="#modules">Capabilities</a>
          <a href="#workflow">How it works</a>
          <Link to="/login" className="nav-login">Sign in</Link>
          <Link to="/register" className="nav-launch">Launch platform</Link>
        </nav>
      </header>

      <main>
        <section className="landing-hero">
          <div className="hero-copy">
            <p className="system-status"><span /> Investigation system online</p>
            <h1>Intelligence that detects.<br /><strong>Security that protects.</strong></h1>
            <p className="hero-summary">Analyze suspicious digital content, review the evidence, and understand possible consequences before you act.</p>
            <div className="hero-actions">
              <Link to="/register" className="primary-action">Launch security dashboard <span aria-hidden="true">↗</span></Link>
              <a href="#modules" className="secondary-action">Explore detection modules</a>
            </div>
          </div>

          <div className="signal-visual" aria-label="CYBERQUENCE threat analysis visualization">
            <div className="signal-grid" />
            <div className="signal-orbit orbit-one" />
            <div className="signal-orbit orbit-two" />
            <div className="signal-core">
              <span>AI</span>
              <b>CORE</b>
            </div>
            <div className="signal-node node-url"><span>URL</span><b>Verified</b></div>
            <div className="signal-node node-text"><span>TEXT</span><b>4 indicators</b></div>
            <div className="signal-node node-evidence"><span>EVIDENCE</span><b>Linked</b></div>
            <div className="signal-caption"><span className="live-pulse" /> Analysis engine <strong>Ready</strong></div>
          </div>
        </section>

        <section id="modules" className="module-section">
          <div className="section-heading">
            <p>Detection surface</p>
            <h2>Three ways to examine a threat.</h2>
          </div>
          <div className="module-grid">
            {modules.map(([title, text, number]) => (
              <article key={title}>
                <span className="module-number">{number}</span>
                <h3>{title}</h3>
                <p>{text}</p>
                <Link to="/register">Open scanner <span aria-hidden="true">→</span></Link>
              </article>
            ))}
          </div>
        </section>

        <section id="workflow" className="workflow-section">
          <div className="section-heading">
            <p>Analysis workflow</p>
            <h2>From submitted content to explainable action.</h2>
          </div>
          <ol>
            <li><span>1</span><div><h3>Submit</h3><p>Choose text, a link or a file you control.</p></div></li>
            <li><span>2</span><div><h3>Extract</h3><p>Read available evidence and OCR or document text.</p></div></li>
            <li><span>3</span><div><h3>Analyze</h3><p>Run existing rules and connected ML modules.</p></div></li>
            <li><span>4</span><div><h3>Act safely</h3><p>Review confidence, consequences and next steps.</p></div></li>
          </ol>
        </section>
      </main>

      <footer className="landing-footer">
        <p>CYBERQUENCE AI · Explainable digital-safety research platform</p>
        <p>Not a substitute for official fraud reporting or professional advice.</p>
      </footer>
    </div>
  );
}
