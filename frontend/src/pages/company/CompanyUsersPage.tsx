import React from "react";
import { UserAccessPanel } from "../../components/UserAccessPanel";

export const CompanyUsersPage: React.FC = () => {
  return (
    <div>
      <div className="mb-4">
        <h4 className="fw-bold mb-1">Company Users</h4>
        <p className="text-muted small mb-0">Manage user accounts, role assignments, and access revocation</p>
      </div>
      <UserAccessPanel />
    </div>
  );
};
