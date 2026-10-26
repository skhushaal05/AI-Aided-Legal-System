
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import LoginDropdown from "../components/LoginDropdown";
import vritonaLogo from "../assets/vritona-logo.jpeg";

function Landing({ onLogin }) {
  const [accountOpen, setAccountOpen] = useState(false);
  const navigate = useNavigate();

  function handleLogin() {
    setAccountOpen(false);
    onLogin?.();
    navigate("/home", { replace: true });
  }

  return (
    <div className="landing-page">
      <header className="landing-header">
        <Link
          to="/"
          className="landing-brand"
          aria-label="VRITONA home"
        >
          <img
            src={vritonaLogo}
            alt="VRITONA"
            className="landing-vritona-logo"
          />
        </Link>

        <div className="landing-header-actions">
          <button
            type="button"
            className="try-now-button"
            onClick={() => navigate("/try-now")}
          >
            Try Now
          </button>

          <button
            type="button"
            className="account-button"
            onClick={() => setAccountOpen((open) => !open)}
            aria-label="Open account menu"
            aria-expanded={accountOpen}
            aria-haspopup="true"
          >
            <svg
              width="22"
              height="22"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.6"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <circle cx="12" cy="8" r="3.2" />
              <path d="M5.5 20c.7-3.4 3-5.2 6.5-5.2s5.8 1.8 6.5 5.2" />
            </svg>
          </button>
        </div>
      </header>

      {accountOpen && (
        <LoginDropdown
          isOpen={accountOpen}
          onLogin={handleLogin}
        />
      )}

      <main className="landing-main">
        <section className="landing-copy">
          <p className="eyebrow">
            WORKPLACE SAFETY &amp; COMPLIANCE
          </p>

          <h1>
            A safer workplace
            <br />
            begins with
            <br />
            awareness.
          </h1>

          <p className="landing-description">
            VRITONA helps organizations understand, manage
            and strengthen their workplace safety practices
            while making important information easier to access.
          </p>

          <div className="landing-rule" />

          <p className="landing-note">
            Prevention · Awareness · Accountability
          </p>
        </section>

        <section className="landing-side">
          <p className="side-number">01</p>
          <p>
            Creating workplaces where every person can work
            with dignity, safety and respect.
          </p>
        </section>
      </main>

      <footer className="landing-footer">
        <span>Workplace safety &amp; awareness platform</span>

        <div>
          <a href="#privacy">Privacy Policy</a>
          <a href="#terms">Terms of Service</a>
        </div>
      </footer>
    </div>
  );
}

export default Landing;
