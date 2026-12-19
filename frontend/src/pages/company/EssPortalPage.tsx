import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";
import { PhoneInput } from "../../components/PhoneInput";

export const EssPortalPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.get("/company/hr/ess/me/").then((res) => {
      setData(res.data);
      if (res.data.employee) {
        setPhone(res.data.employee.phone || "");
        setAddress(res.data.employee.current_address || "");
      }
    });
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(false);
    await api.patch("/company/hr/ess/me/", { phone, current_address: address });
    setSaved(true);
  };

  if (!data) return <div className="text-center py-5"><div className="spinner-border text-primary" /></div>;
  if (!data.employee) {
    return (
      <div className="r2s-card p-4">
        <h5 className="fw-bold mb-1">Employee Self-Service</h5>
        <p className="text-muted small mb-0">No employee profile is linked to your user account yet.</p>
      </div>
    );
  }

  const emp = data.employee;
  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h4 className="fw-bold mb-1">My Profile (Employee Self-Service)</h4>
          <p className="text-muted small mb-0">{emp.employee_code} · {emp.designation_title || "Employee"}</p>
        </div>
        <StatusBadge status={emp.employment_status} />
      </div>

      {saved && <div className="alert alert-success py-2 small">Contact details updated.</div>}

      <div className="row g-4">
        <div className="col-lg-6">
          <form onSubmit={handleSave} className="r2s-card p-4">
            <h6 className="fw-bold mb-3">My Contact Details</h6>
            <div className="mb-3">
              <label className="form-label small fw-medium">Phone</label>
              <PhoneInput value={phone} onChange={setPhone} />
            </div>
            <div className="mb-3">
              <label className="form-label small fw-medium">Current Address</label>
              <textarea className="form-control" rows={3} value={address} onChange={(e) => setAddress(e.target.value)} />
            </div>
            <button type="submit" className="btn btn-primary">Update My Details</button>
          </form>
        </div>

        <div className="col-lg-6">
          <div className="r2s-card p-4">
            <h6 className="fw-bold mb-3">My Onboarding Checklist</h6>
            {(data.onboarding_tasks || []).map((t: any) => (
              <div key={t.id} className="d-flex justify-content-between py-2 border-bottom small">
                <span>{t.title}</span>
                <StatusBadge status={t.is_completed ? "Active" : "Pending"} />
              </div>
            ))}
            {(!data.onboarding_tasks || data.onboarding_tasks.length === 0) && (
              <div className="text-muted small">No onboarding tasks.</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
