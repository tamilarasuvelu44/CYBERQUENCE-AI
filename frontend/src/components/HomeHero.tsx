// @ts-ignore CSS is loaded by the bundler; TypeScript has no declaration for it.
import "./HomeHero.css";
export default function HomeHero() {
  return (
    <section className="cyber-hero">

      <div className="hero-left">

        <span className="hero-tag">
          NEXT GENERATION CYBERSECURITY
        </span>

        <h1>
          CYBERQUENCE <span>AI</span>
        </h1>

        <h2>
          Detect. Analyze. Protect.
        </h2>

        <p>
          Advanced cybersecurity powered by
          Machine Learning and Cloud Computing.
          Detect phishing URLs, suspicious
          messages and dangerous screenshots.
        </p>

        <div className="hero-buttons">
          <a href="/scanner" className="scan-button">
            Start Scanning →
          </a>

          <a href="/dashboard" className="dashboard-button">
            View Dashboard
          </a>
        </div>

        <div className="hero-points">
          <span>✓ AI Detection</span>
          <span>✓ Cloud Powered</span>
          <span>✓ Multi-Modal Analysis</span>
        </div>

      </div>

      <div className="hero-right">
        <img
          src="/images/cyberquence-hero.webp"
          alt="3D CYBERQUENCE AI cybersecurity shield"
          className="hero-image"
        />

        <div className="floating-card card-url">
          🔗 URL Detection
        </div>

        <div className="floating-card card-text">
          🛡️ Threat Intelligence
        </div>
      </div>

    </section>
  );
}
