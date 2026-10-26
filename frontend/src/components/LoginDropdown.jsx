
import { useState } from "react";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

function LoginDropdown({ isOpen, onLogin }) {
  const [mode, setMode] = useState("selection");

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);

  if (!isOpen) {
    return null;
  }

  function resetMessages() {
    setError("");
    setSuccess("");
  }

  function changeMode(nextMode) {
    setMode(nextMode);
    resetMessages();
  }

  function validateEmail(value) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value.trim());
  }

  async function sendRequest(endpoint, payload) {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      credentials: "include",
      body: JSON.stringify(payload),
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      const detail = data.detail || data.message;

      throw new Error(
        typeof detail === "string"
          ? detail
          : "Request failed. Please check your details and try again."
      );
    }

    return data;
  }

  async function handleLogin(event) {
    event.preventDefault();
    resetMessages();

    const normalizedEmail = email.trim().toLowerCase();

    if (!normalizedEmail || !password) {
      setError("Please enter your email and password.");
      return;
    }

    if (!validateEmail(normalizedEmail)) {
      setError("Please enter a valid email address.");
      return;
    }

    try {
      setLoading(true);

      const data = await sendRequest("/api/login", {
        email: normalizedEmail,
        password,
      });

      setSuccess("Login successful!");

      // Pass the response to the parent if it needs user information.
      // Prefer an HttpOnly cookie for session authentication.
      onLogin?.(data);
    } catch (err) {
      setError(
        err.message || "Unable to log in. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleSignup(event) {
    event.preventDefault();
    resetMessages();

    const normalizedEmail = email.trim().toLowerCase();
    const normalizedName = fullName.trim();

    if (!normalizedName || !normalizedEmail || !password) {
      setError("Please fill in all required fields.");
      return;
    }

    if (!validateEmail(normalizedEmail)) {
      setError("Please enter a valid email address.");
      return;
    }

    if (password.length < 8) {
      setError("Your password must be at least 8 characters long.");
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    try {
      setLoading(true);

      await sendRequest("/api/signup", {
        full_name: normalizedName,
        email: normalizedEmail,
        password,
      });

      setEmail(normalizedEmail);
      setPassword("");
      setConfirmPassword("");
      setFullName("");

      setMode("login");
      setSuccess("Account created successfully. Please sign in.");
    } catch (err) {
      setError(
        err.message || "Unable to create your account. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-dropdown">
      {mode === "selection" && (
        <>
          <p className="auth-label">ACCOUNT</p>

          <h2>Welcome</h2>

          <p className="auth-description">
            Sign in to your POSH account or create a new
            account to continue.
          </p>

          <button
            type="button"
            className="auth-primary"
            onClick={() => changeMode("login")}
          >
            Login
          </button>

          <button
            type="button"
            className="auth-secondary"
            onClick={() => changeMode("signup")}
          >
            Sign Up
          </button>
        </>
      )}

      {mode === "login" && (
        <>
          <p className="auth-label">ACCOUNT / LOGIN</p>

          <h2>Sign in</h2>

          <p className="auth-description">
            Enter your email and password to continue.
          </p>

          {error && (
            <p className="auth-error" role="alert">
              {error}
            </p>
          )}

          {success && (
            <p className="auth-success" role="status">
              {success}
            </p>
          )}

          <form onSubmit={handleLogin}>
            <label htmlFor="login-email">Email</label>

            <input
              id="login-email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
              autoComplete="email"
              required
            />

            <label htmlFor="login-password">Password</label>

            <input
              id="login-password"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Enter your password"
              autoComplete="current-password"
              required
            />

            <button
              type="submit"
              className="auth-primary"
              disabled={loading}
            >
              {loading ? "Signing in..." : "Login"}
            </button>
          </form>

          <p className="auth-description">
            Don't have an account?{" "}
            <button
              type="button"
              className="auth-back"
              onClick={() => changeMode("signup")}
              disabled={loading}
            >
              Sign up
            </button>
          </p>

          <button
            type="button"
            className="auth-back"
            onClick={() => changeMode("selection")}
            disabled={loading}
          >
            Back
          </button>
        </>
      )}

      {mode === "signup" && (
        <>
          <p className="auth-label">ACCOUNT / REGISTRATION</p>

          <h2>Create account</h2>

          <p className="auth-description">
            Create your account to get started with POSH.
          </p>

          {error && (
            <p className="auth-error" role="alert">
              {error}
            </p>
          )}

          {success && (
            <p className="auth-success" role="status">
              {success}
            </p>
          )}

          <form onSubmit={handleSignup}>
            <label htmlFor="signup-name">Full name</label>

            <input
              id="signup-name"
              type="text"
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              placeholder="Your full name"
              autoComplete="name"
              maxLength={100}
              required
            />

            <label htmlFor="signup-email">Email</label>

            <input
              id="signup-email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
              autoComplete="email"
              required
            />

            <label htmlFor="signup-password">Password</label>

            <input
              id="signup-password"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="At least 8 characters"
              autoComplete="new-password"
              minLength={8}
              required
            />

            <label htmlFor="signup-confirm-password">
              Confirm password
            </label>

            <input
              id="signup-confirm-password"
              type="password"
              value={confirmPassword}
              onChange={(event) =>
                setConfirmPassword(event.target.value)
              }
              placeholder="Re-enter your password"
              autoComplete="new-password"
              minLength={8}
              required
            />

            <button
              type="submit"
              className="auth-primary"
              disabled={loading}
            >
              {loading ? "Creating account..." : "Create Account"}
            </button>
          </form>

          <p className="auth-description">
            Already have an account?{" "}
            <button
              type="button"
              className="auth-back"
              onClick={() => changeMode("login")}
              disabled={loading}
            >
              Sign in
            </button>
          </p>

          <button
            type="button"
            className="auth-back"
            onClick={() => changeMode("selection")}
            disabled={loading}
          >
            Back
          </button>
        </>
      )}
    </div>
  );
}

export default LoginDropdown;
