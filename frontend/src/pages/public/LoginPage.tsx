import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { ShieldCheck } from "lucide-react";
import { useAuth } from "../../contexts/AuthContext";
import r2sLogo from "../../assets/r2s-wordmark.svg";

interface LoginForm {
  email: string;
  password: string;
}

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<LoginForm>();
  const [serverError, setServerError] = useState("");

  const onSubmit = async (data: LoginForm) => {
    setServerError("");
    try {
      const { user } = await login(data.email, data.password);
      navigate(user.is_super_admin ? "/saas/dashboard" : "/company/dashboard");
    } catch (err: any) {
      setServerError(err.response?.data?.error?.message || "Invalid email or password.");
    }
  };

  return (
    <div className="min-vh-100 d-flex align-items-center justify-content-center p-3" style={{ background: "#0f172a" }}>
      <div className="card border-0 shadow-lg" style={{ maxWidth: 420, width: "100%", borderRadius: 16 }}>
        <div className="card-body p-4 p-md-5">
          <div className="d-flex align-items-center gap-3 mb-4">
            <div className="r2s-logo-pill" style={{ width: 62, height: 42 }}>
              <img
                src={r2sLogo}
                alt="R2S HRMS Cloud"
                style={{ width: "100%", height: "100%", objectFit: "contain", display: "block" }}
              />
            </div>
            <div className="border-start ps-3">
              <h5 className="fw-bold mb-0">R2S HRMS Cloud</h5>
              <small className="text-muted">Enterprise Multi-Tenant Platform</small>
            </div>
          </div>

          <h4 className="fw-bold mb-1">Sign in to your account</h4>
          <p className="text-muted small mb-4">Enter your work email and password to continue.</p>

          {serverError && <div className="alert alert-danger py-2 small">{serverError}</div>}

          <form onSubmit={handleSubmit(onSubmit)}>
            <div className="mb-3">
              <label className="form-label small fw-medium">Work Email</label>
              <input
                type="email"
                className={`form-control ${errors.email ? "is-invalid" : ""}`}
                placeholder="name@company.com"
                {...register("email", { required: "Email is required" })}
              />
              {errors.email && <div className="invalid-feedback">{errors.email.message}</div>}
            </div>

            <div className="mb-3">
              <div className="d-flex justify-content-between align-items-center">
                <label className="form-label small fw-medium">Password</label>
                <Link to="/forgot-password" className="small text-decoration-none">
                  Forgot password?
                </Link>
              </div>
              <input
                type="password"
                className={`form-control ${errors.password ? "is-invalid" : ""}`}
                placeholder="••••••••"
                {...register("password", { required: "Password is required" })}
              />
              {errors.password && <div className="invalid-feedback">{errors.password.message}</div>}
            </div>

            <button type="submit" disabled={isSubmitting} className="btn btn-primary w-100 py-2 fw-semibold">
              {isSubmitting ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <div className="mt-3 text-center small">
            New to R2S HRMS?{" "}
            <Link to="/register" className="fw-semibold text-decoration-none">
              Register Company (14-Day Free Trial)
            </Link>
          </div>

          <div className="mt-3 pt-3 border-top d-flex align-items-center justify-content-between text-muted small">
            <span className="d-inline-flex align-items-center gap-1">
              <ShieldCheck size={16} className="text-success" /> Tenant-isolated &amp; JWT
            </span>
            <Link to="/" className="text-decoration-none text-muted">
              ← Home
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
