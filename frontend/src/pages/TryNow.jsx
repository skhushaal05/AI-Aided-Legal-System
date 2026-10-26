
import { useNavigate } from "react-router-dom";

function TryNow() {
  const navigate = useNavigate();

  return (
    <div className="simple-page">
      <div className="simple-page-content">
        <p className="eyebrow">EXPLORE VRITONA</p>

        <h1>
          Discover a safer
          <br />
          workplace.
        </h1>

        <p>
          Explore how VRITONA helps people understand workplace
          safety, learn about POSH regulations, and navigate
          complaint-related processes.
        </p>

        <div className="simple-page-rule" />

        <div className="product-feature">
          <span>01</span>
          <div>
            <h3>Law Chatbot</h3>
            <p>
              Learn about workplace safety and POSH-related
              legal information.
            </p>
          </div>
        </div>

        <div className="product-feature">
          <span>02</span>
          <div>
            <h3>Complaint Management</h3>
            <p>
              Understand the complaint submission and
              review process.
            </p>
          </div>
        </div>

        <button
          type="button"
          className="auth-primary"
          onClick={() => navigate("/")}
        >
          Back to Home
        </button>
      </div>
    </div>
  );
}

export default TryNow;
