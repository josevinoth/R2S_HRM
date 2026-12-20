import React, { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api from "../../services/api";

export const ResetPasswordPage: React.FC = () => {
  const [params] = useSearchParams();
  const initialToken = (params.get("token") || "").trim();
  const [token, setToken] = useState(initialToken);
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setMessage("");
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setLoading(true);
    try {
      const res = await api.post("/auth/reset-password/", {
        token: token.trim(),
        new_password: password,
      });
      setMessage(res.data.message);
      setPassword("");
      setConfirmPassword("");
    } catch (err: any) {
      const apiErr = err.response?.data?.error;
      const details = apiErr?.details;
      let detailMsg = "";
      if (details && typeof details === "object") {
        detailMsg = Object.values(details)
          .flat()
          .map((v) => String(v))
          .join(" ");
      }
      setError(detailMsg || apiErr?.message || "Failed to reset password.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-vh-100 d-flex align-items-center justify-content-center p-3" style={{ background: "#0f172a" }}>
      <div className="card border-0 shadow-lg" style={{ maxWidth: 440, width: "100%", borderRadius: 16 }}>
        <div className="card-body p-4 p-md-5">
          <h4 className="fw-bold mb-1">Reset Password</h4>
          <p className="text-muted small mb-4">Choose a strong new password (minimum 8 characters, avoid common words or all numbers).</p>

          {!initialToken && !message && (
            <div className="alert alert-warning small">
              Reset token not found in URL. Paste the token below or{" "}
              <Link to="/forgot-password" className="alert-link">request a new reset link</Link>.
            </div>
          )}

          {message && (
            <div className="alert alert-success small">
              <div>{message}</div>
              <Link to="/login" className="btn btn-sm btn-success mt-2 w-100">Sign In Now</Link>
            </div>
          )}
          {error && <div className="alert alert-danger small">{error}</div>}

          {!message && (
            <form onSubmit={handleSubmit}>
              {!initialToken && (
                <div className="mb-3">
                  <label className="form-label small fw-medium">Reset Token</label>
                  <input
                    required
                    className="form-control font-monospace small"
                    placeholder="Paste UUID token from reset link"
                    value={token}
                    onChange={(e) => setToken(e.target.value)}
                  />
                </div>
              )}
              <div className="mb-3">
                <label className="form-label small fw-medium">New Password</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  className="form-control"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </div>
              <div className="mb-3">
                <label className="form-label small fw-medium">Confirm New Password</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  className="form-control"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                />
              </div>
              <button type="submit" disabled={loading || !token.trim()} className="btn btn-primary w-100">
                {loading ? "Resetting..." : "Reset Password"}
              </button>
            </form>
          )}
          <div className="mt-3 text-center">
            <Link to="/login" className="small text-decoration-none">Back to Sign In</Link>
          </div>
        </div>
      </div>
    </div>
  );
};
