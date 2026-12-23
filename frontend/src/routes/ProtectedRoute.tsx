import React from "react";
import { Link, Navigate } from "react-router-dom";
import { Lock } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";

interface ProtectedRouteProps {
  children: React.ReactNode;
  requireSuperAdmin?: boolean;
  requireCompanyUser?: boolean;
  requiredModule?: string;
  requiredAnyPermission?: string[];
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({
  children,
  requireSuperAdmin = false,
  requireCompanyUser = false,
  requiredModule,
  requiredAnyPermission,
}) => {
  const { user, loading, hasModule, hasPermission, enabledModules } = useAuth();

  if (loading) {
    return (
      <div className="d-flex justify-content-center align-items-center vh-100">
        <div className="spinner-border text-primary" role="status" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (requireSuperAdmin && !user.is_super_admin) {
    return <Navigate to="/company/dashboard" replace />;
  }

  if (requireCompanyUser && user.is_super_admin) {
    return <Navigate to="/saas/dashboard" replace />;
  }

  if (requiredModule && !hasModule(requiredModule)) {
    return (
      <div className="r2s-card p-5 text-center" style={{ maxWidth: 560, margin: "2rem auto" }}>
        <div className="d-inline-flex p-3 rounded-circle bg-warning-subtle text-warning-emphasis mb-3">
          <Lock size={28} />
        </div>
        <h4 className="fw-bold mb-2">Module Restricted by Subscription</h4>
        <p className="text-muted small mb-3">
          The <strong>{requiredModule}</strong> module is not included in your active subscription plan.
          {enabledModules.length > 0 && (
            <> Your enabled modules: <strong>{enabledModules.join(", ")}</strong>.</>
          )}
        </p>
        <Link to="/company/subscription" className="btn btn-primary btn-sm">
          View Subscription &amp; Entitlements
        </Link>
      </div>
    );
  }

  if (
    requiredAnyPermission &&
    requiredAnyPermission.length > 0 &&
    !requiredAnyPermission.some((perm) => hasPermission(perm))
  ) {
    return (
      <div className="r2s-card p-5 text-center" style={{ maxWidth: 560, margin: "2rem auto" }}>
        <div className="d-inline-flex p-3 rounded-circle bg-danger-subtle text-danger mb-3">
          <Lock size={28} />
        </div>
        <h4 className="fw-bold mb-2">Access Restricted</h4>
        <p className="text-muted small mb-3">
          This section is restricted to authorised HR, Payroll, or Company Administrators.
          Please use your Employee Self-Service portal instead.
        </p>
        <Link to="/company/dashboard" className="btn btn-primary btn-sm">
          Go to My Workspace
        </Link>
      </div>
    );
  }

  return <>{children}</>;
};
