
  import { useState } from "react";
  import { Link } from "react-router-dom";
  import Sidebar from "./Sidebar";
  import vritonaLogo from "../assets/vritona-logo.jpeg";

  function Navbar({ onLogout }) {
    const [sidebarOpen, setSidebarOpen] = useState(false);

    function closeSidebar() {
      setSidebarOpen(false);
    }

    function handleLogout() {
      closeSidebar();
      onLogout?.();
    }

    return (
      <>
        <header className="home-navbar">
          <div className="home-navbar-left">
            <button
              type="button"
              className="menu-button"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation menu"
              aria-expanded={sidebarOpen}
            >
              <svg
                width="24"
                height="24"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.7"
                strokeLinecap="round"
                aria-hidden="true"
              >
                <path d="M3 6h18" />
                <path d="M3 12h18" />
                <path d="M3 18h18" />
              </svg>
            </button>
          </div>

          <Link to="/" className="home-logo" aria-label="VRITONA home">
            <img
              src={vritonaLogo}
              alt="VRITONA"
              className="vritona-logo"
            />
          </Link>

          <nav className="home-nav-links" aria-label="Main navigation">
            <Link to="/about">About</Link>
            <Link to="/products">Products</Link>

            <button
              type="button"
              className="home-account"
              aria-label="Account"
              title="Account"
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
          </nav>
        </header>

        <Sidebar
          isOpen={sidebarOpen}
          onClose={closeSidebar}
          onLogout={handleLogout}
        />
      </>
    );
  }

  export default Navbar;
