
import { useState } from "react";
import "./LawChatbotWidget.css";

export default function LawChatbotWidget() {
  const [open, setOpen] = useState(false);

  return (
    <div className="law-chat-widget">
      {open && (
        <section className="law-chat-window">
          <header className="law-chat-header">
            <div>
              <strong>Vritona Legal Assistant</strong>
              <small>POSH Law Chatbot</small>
            </div>

            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close chatbot"
            >
              ×
            </button>
          </header>

          <iframe
            className="law-chat-frame"
            src="http://localhost:3000"
            title="Vritona Legal Assistant"
            allow="clipboard-write"
          />
        </section>
      )}

      <button
        type="button"
        className="law-chat-launcher"
        onClick={() => setOpen((value) => !value)}
        aria-label={open ? "Close chatbot" : "Open chatbot"}
        aria-expanded={open}
      >
        {open ? "×" : "💬"}
      </button>
    </div>
  );
}
