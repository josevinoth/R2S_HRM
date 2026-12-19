import React, { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api from "../../services/api";

export const ResetPasswordPage: React.FC = () => {
  const [params] = useSearchParams();
  const token = params.get("token") || "";
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.post("/auth/reset-password/", { token, new_password: password });
      setMessage(res.data.message);
    } catch (err: any) {
      setError(err.response?.data?.error?.message || "Failed to reset password.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-vh-100 d-flex align-items-center justify-content-center p-3" style={{ background: "#0f172a" }}>
      <div className="card border-0 shadow-lg" style={{ maxWidth: 420, width: "100%", borderRadius: 16 }}>
        <div className="card-body p-4 p-md-5">
          <h4 className="fw-bold mb-1">Reset Password</h4>
          <p className="text-muted small mb-4">Choose a strong new password (minimum 8 characters).</p>
          {message && <div className="alert alert-success small">{message}</div>}
          {error && <div className="alert alert-danger small">{error}</div>}
          <form onSubmit={handleSubmit}>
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
            <button type="submit" disabled={loading || !token} className="btn btn-primary w-100">
              {loading ? "Resetting..." : "Reset Password"}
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
