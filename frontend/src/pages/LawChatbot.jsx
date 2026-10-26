
function LawChatbot() {
  return (
    <div className="simple-page">
      <div className="simple-page-content">
        <p className="eyebrow">
          LAW CHATBOT
        </p>

        <h1>
          Understand the law.
          <br />
          Ask with confidence.
        </h1>

        <p>
          Ask questions about workplace safety,
          POSH regulations and related legal
          information through the POSH Law Chatbot.
        </p>

        <div className="simple-page-rule"></div>

        <div className="product-feature">
          <span>01</span>

          <div>
            <h3>Legal Information</h3>

            <p>
              Get accessible information about
              applicable workplace safety laws
              and POSH provisions.
            </p>
          </div>
        </div>

        {/* ORIGINAL AGENT CHAT UI */}
        <div className="law-chatbot-embed">
          <div className="law-chatbot-embed-heading">
            <p className="eyebrow">VRITONA AI ASSISTANT</p>
            <h2>Ask your legal question</h2>
            <p>
              Get guidance on POSH regulations and workplace safety.
            </p>
          </div>

          <iframe
            src="http://localhost:3000"
            title="Vritona POSH Law Chatbot"
            className="law-chatbot-iframe"
            allow="clipboard-write"
          />
        </div>
      </div>
    </div>
  );
}

export default LawChatbot;
