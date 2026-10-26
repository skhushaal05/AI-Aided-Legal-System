
import { useState } from "react";
import { useNavigate } from "react-router-dom";

function Complaints() {
  const navigate = useNavigate();

  const [stage, setStage] = useState("consent");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [consent, setConsent] = useState(false);

  const [complaint, setComplaint] = useState({
    description: "",
    respondent: "",
    incidentDate: "",
    evidence: null,
  });

  const [message, setMessage] = useState("");

  function handleConsent(event) {
    event.preventDefault();

    if (!firstName.trim() || !lastName.trim() || !consent) {
      return;
    }

    setStage("form");
  }

  function updateComplaint(event) {
    const { name, value, files } = event.target;

    setComplaint((previous) => ({
      ...previous,
      [name]: name === "evidence" ? files?.[0] ?? null : value,
    }));
  }

  function handleReview(event) {
    event.preventDefault();
    setStage("review");
  }

  function cancelFiling() {
    setConsent(false);
    setStage("cancelled");
  }

  function handleFinalSubmit() {
    // Frontend demonstration only.
    // Connect this step to your backend before production use.
    setMessage(
      "Your details have been reviewed, but no complaint has been saved or formally submitted. Backend integration is required for formal submission."
    );
    setStage("confirmation");
  }

  function restart() {
    setStage("consent");
    setFirstName("");
    setLastName("");
    setConsent(false);
    setComplaint({
      description: "",
      respondent: "",
      incidentDate: "",
      evidence: null,
    });
    setMessage("");
  }

  return (
    <div className="simple-page">
      <div className="simple-page-content complaint-page">
        <p className="eyebrow">VRITONA · COMPLAINTS</p>

        {/* STEP 1: CONSENT */}
        {stage === "consent" && (
          <>
            <h1>
              Do you really wish
              <br />
              to file a complaint?
            </h1>

            <p className="consent-intro">
              Before the complaint-filing process begins, please read
              the following information and confirm your decision.
            </p>

            <div className="simple-page-rule" />

            <form onSubmit={handleConsent} className="complaint-form">
              <div className="consent-name-fields">
                <div className="consent-field">
                  <label htmlFor="firstName">First name *</label>
                  <input
                    id="firstName"
                    type="text"
                    autoComplete="given-name"
                    placeholder="First"
                    value={firstName}
                    onChange={(event) =>
                      setFirstName(event.target.value)
                    }
                    required
                  />
                </div>

                <div className="consent-field">
                  <label htmlFor="lastName">Last name *</label>
                  <input
                    id="lastName"
                    type="text"
                    autoComplete="family-name"
                    placeholder="Last"
                    value={lastName}
                    onChange={(event) =>
                      setLastName(event.target.value)
                    }
                    required
                  />
                </div>
              </div>

              <p className="consent-declaration">
                I,{" "}
                <strong>
                  {firstName.trim() || "________________"}{" "}
                  {lastName.trim()}
                </strong>
                , wish to make an informed decision about initiating
                a workplace complaint through VRITONA.
              </p>

              <h2 className="consent-section-title">
                Acknowledgment of Rights
              </h2>

              <p className="consent-subheading">
                I understand that:
              </p>

              <ul className="consent-rights-list">
                <li>
                  I am choosing whether to begin the complaint-filing
                  process.
                </li>
                <li>
                  I should provide accurate information to the best
                  of my knowledge.
                </li>
                <li>
                  My personal information will be handled according
                  to the applicable privacy policy and complaint-
                  handling procedures.
                </li>
                <li>
                  I can review the complaint details before final
                  submission.
                </li>
              </ul>

              <p className="consent-withdrawal">
                I can stop this process before submitting my complaint.
                Withdrawal after formal submission is subject to the
                applicable complaint-handling procedures.
              </p>

              <div className="consent-option">
                <input
                  id="consent"
                  type="checkbox"
                  checked={consent}
                  onChange={(event) =>
                    setConsent(event.target.checked)
                  }
                  required
                />

                <label htmlFor="consent">
                  I have read and understood the information above.
                  I voluntarily consent to begin the complaint-filing
                  process.
                </label>
              </div>

              <div className="complaint-actions">
                <button
                  type="submit"
                  className="complaint-primary-button"
                  disabled={
                    !firstName.trim() ||
                    !lastName.trim() ||
                    !consent
                  }
                >
                  Yes, proceed to file complaint
                </button>

                <button
                  type="button"
                  className="complaint-secondary-button"
                  onClick={cancelFiling}
                >
                  No, cancel
                </button>
              </div>

              <p className="consent-footnote">
                Providing consent here begins the process only. It
                does not itself submit a complaint.
              </p>
            </form>
          </>
        )}

        {/* STEP 2: CONSENT DECLINED */}
        {stage === "cancelled" && (
          <>
            <h1>
              You have chosen
              <br />
              not to proceed.
            </h1>

            <p>
              The complaint-filing process has not started. No complaint
              has been submitted through this page.
            </p>

            <div className="simple-page-rule" />

            <button
              type="button"
              className="complaint-primary-button"
              onClick={() => navigate("/home", { replace: true })}
            >
              Return to Home
            </button>
          </>
        )}

        {/* STEP 3: COMPLAINT FORM */}
        {stage === "form" && (
          <>
            <h1>
              Tell us what
              <br />
              happened.
            </h1>

            <p>
              Provide the details of your concern. Your information
              has not yet been submitted.
            </p>

            <div className="simple-page-rule" />

            <form onSubmit={handleReview} className="complaint-form">
              <p className="complaint-complainant">
                Complainant:{" "}
                <strong>
                  {firstName} {lastName}
                </strong>
              </p>

              <label htmlFor="description">
                Describe the incident *
              </label>

              <textarea
                id="description"
                name="description"
                value={complaint.description}
                onChange={updateComplaint}
                placeholder="Describe what happened..."
                rows={5}
                required
              />

              <label htmlFor="respondent">
                Person(s) the complaint is against *
              </label>

              <input
                id="respondent"
                name="respondent"
                type="text"
                value={complaint.respondent}
                onChange={updateComplaint}
                placeholder="Enter the person(s) involved"
                required
              />

              <label htmlFor="incidentDate">
                Date of incident, if known
              </label>

              <input
                id="incidentDate"
                name="incidentDate"
                type="date"
                value={complaint.incidentDate}
                onChange={updateComplaint}
              />

              <label htmlFor="evidence">
                Supporting evidence (optional)
              </label>

              <input
                id="evidence"
                name="evidence"
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,.doc,.docx"
                onChange={updateComplaint}
              />

              {complaint.evidence && (
                <p className="evidence-filename">
                  Selected file: {complaint.evidence.name}
                </p>
              )}

              <div className="complaint-actions">
                <button
                  type="button"
                  className="complaint-secondary-button"
                  onClick={() => setStage("consent")}
                >
                  Back to Consent
                </button>

                <button
                  type="submit"
                  className="complaint-primary-button"
                >
                  Review Complaint
                </button>
              </div>
            </form>
          </>
        )}

        {/* STEP 4: REVIEW */}
        {stage === "review" && (
          <>
            <h1>
              Review your
              <br />
              complaint details.
            </h1>

            <p>
              Verify the information below before continuing.
            </p>

            <div className="simple-page-rule" />

            <div className="complaint-review-item">
              <strong>Complainant</strong>
              <p>{firstName} {lastName}</p>
            </div>

            <div className="complaint-review-item">
              <strong>Person(s) involved</strong>
              <p>{complaint.respondent}</p>
            </div>

            <div className="complaint-review-item">
              <strong>Incident date</strong>
              <p>{complaint.incidentDate || "Not provided"}</p>
            </div>

            <div className="complaint-review-item">
              <strong>Incident description</strong>
              <p className="complaint-review-description">
                {complaint.description}
              </p>
            </div>

            <div className="complaint-review-item">
              <strong>Evidence</strong>
              <p>
                {complaint.evidence?.name || "No file attached"}
              </p>
            </div>

            <div className="complaint-actions">
              <button
                type="button"
                className="complaint-secondary-button"
                onClick={() => setStage("form")}
              >
                Edit Details
              </button>

              <button
                type="button"
                className="complaint-primary-button"
                onClick={handleFinalSubmit}
              >
                Confirm and Continue
              </button>
            </div>

            <p className="consent-footnote">
              This demonstration does not formally submit or save
              your complaint. Backend integration is required.
            </p>
          </>
        )}

        {/* STEP 5: FRONTEND CONFIRMATION */}
        {stage === "confirmation" && (
          <>
            <h1>Review completed.</h1>

            <p>{message}</p>

            <div className="simple-page-rule" />

            <button
              type="button"
              className="complaint-primary-button"
              onClick={restart}
            >
              Return to Start
            </button>
          </>
        )}
      </div>
    </div>
  );
}

export default Complaints;
