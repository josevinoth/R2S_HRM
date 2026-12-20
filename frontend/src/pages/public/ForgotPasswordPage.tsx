import React, { useState } from "react";
import { Link } from "react-router-dom";
import api from "../../services/api";

export const ForgotPasswordPage: React.FC = () => {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [devResetUrl, setDevResetUrl] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage("");
    setDevResetUrl("");
    setError("");
    setLoading(true);
    try {
      const res = await api.post("/auth/forgot-password/", { email });
      setMessage(res.data.message);
      if (res.data.dev_reset_url) {
        setDevResetUrl(res.data.dev_reset_url);
      }
    } catch (err: any) {
      setError(err.response?.data?.error?.message || "Unable to process password reset request.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-vh-100 d-flex align-items-center justify-content-center p-3" style={{ background: "#0f172a" }}>
      <div className="card border-0 shadow-lg" style={{ maxWidth: 440, width: "100%", borderRadius: 16 }}>
        <div className="card-body p-4 p-md-5">
          <h4 className="fw-bold mb-1">Forgot Password</h4>
          <p className="text-muted small mb-4">We will generate a password reset link for your account.</p>
          {message && <div className="alert alert-success small">{message}</div>}
          {devResetUrl && (
            <div className="alert alert-info small">
              <div className="fw-semibold mb-1">Local Dev Reset Link (Console Email Mode):</div>
              <Link to={devResetUrl} className="btn btn-sm btn-primary w-100 mt-1">
                Open Reset Password Page
              </Link>
            </div>
          )}
          {error && <div className="alert alert-danger small">{error}</div>}
          <form onSubmit={handleSubmit}>
            <div className="mb-3">
              <label className="form-label small fw-medium">Email Address</label>
              <input
                type="email"
                required
                className="form-control"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <button type="submit" disabled={loading} className="btn btn-primary w-100">
              {loading ? "Sending..." : "Send Reset Link"}
            </button>
          </form>
          <div className="mt-3 text-center">
            <Link to="/login" className="small text-decoration-none">Back to Sign In</Link>
          </div>
        </div>
      </div>
    </div>
  );
};
