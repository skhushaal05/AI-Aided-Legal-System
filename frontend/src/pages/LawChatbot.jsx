
import { useEffect, useRef } from "react";

function LawChatbot() {
  const slotRef = useRef(null);
  const chatbotRef = useRef(null);

  useEffect(() => {
    const slot = slotRef.current;
    const chatbot = chatbotRef.current;

    if (!slot || !chatbot) return;

    let animationFrame;

    const updateChatbot = () => {
      const scrollY = window.scrollY;
      const slotRect = slot.getBoundingClientRect();

      const originalTop = slotRect.top + scrollY;
      const originalLeft = slotRect.left;
      const originalWidth = slotRect.width;
      const originalHeight = 680;

      const startY = originalTop - 120;
      const animationDistance = 350;

      const progress = Math.max(
        0,
        Math.min(1, (scrollY - startY) / animationDistance)
      );

      // Restore original position
      if (progress <= 0) {
        chatbot.style.position = "relative";
        chatbot.style.top = "auto";
        chatbot.style.left = "auto";
        chatbot.style.width = "100%";
        chatbot.style.height = `${originalHeight}px`;
        chatbot.style.zIndex = "auto";
        chatbot.style.borderRadius = "18px";
        chatbot.style.margin = "0";
        return;
      }

      // Scroll-linked expansion
      const top = 120 * (1 - progress);
      const left = originalLeft * (1 - progress);

      const width =
        originalWidth * (1 - progress) +
        window.innerWidth * progress;

      const height =
        originalHeight * (1 - progress) +
        window.innerHeight * progress;

      const radius = 18 * (1 - progress);

      chatbot.style.position = "fixed";
      chatbot.style.top = `${top}px`;
      chatbot.style.left = `${left}px`;
      chatbot.style.width = `${width}px`;
      chatbot.style.height = `${height}px`;
      chatbot.style.zIndex = "99999";
      chatbot.style.borderRadius = `${radius}px`;
      chatbot.style.margin = "0";
    };

    const handleScroll = () => {
      cancelAnimationFrame(animationFrame);
      animationFrame = requestAnimationFrame(updateChatbot);
    };

    window.addEventListener("scroll", handleScroll, {
      passive: true,
    });

    window.addEventListener("resize", handleScroll);

    updateChatbot();

    return () => {
      window.removeEventListener("scroll", handleScroll);
      window.removeEventListener("resize", handleScroll);
      cancelAnimationFrame(animationFrame);
    };
  }, []);

  return (
    <div className="simple-page">
      <div className="simple-page-content">

        {/* Page heading */}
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

        {/* Legal information card */}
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

        {/* Chatbot */}
        <div
          className="law-chatbot-slot"
          ref={slotRef}
        >
          <div
            className="law-chatbot-embed"
            ref={chatbotRef}
          >
            {/* LangGraph Agent Chat UI */}
            <iframe
              src="http://localhost:3000"
              title="Vritona POSH Law Chatbot"
              className="law-chatbot-iframe"
              allow="clipboard-write"
            />
          </div>
        </div>

        {/* Extra scrolling space */}
        <div className="law-chatbot-scroll-space"></div>

      </div>
    </div>
  );
}

export default LawChatbot;
