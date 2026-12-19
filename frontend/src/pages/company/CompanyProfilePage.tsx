import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { LogoUploader } from "../../components/LogoUploader";
import { PhoneInput } from "../../components/PhoneInput";

export const CompanyProfilePage: React.FC = () => {
  const [profile, setProfile] = useState<any>(null);
  const [branches, setBranches] = useState<any[]>([]);
  const [logoFile, setLogoFile] = useState<File | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.get("/company/profile/").then((res) => setProfile(res.data.data));
    api.get("/company/branches/").then((res) => setBranches(res.data.results || []));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(false);
    const fd = new FormData();
    [
      "company_name", "legal_company_name", "company_phone", "timezone", "currency",
      "financial_year_start", "registered_address",
    ].forEach((k) => {
      if (profile[k] !== undefined && profile[k] !== null) fd.append(k, profile[k]);
    });
    if (logoFile) fd.append("company_logo", logoFile);
    const res = await api.patch("/company/profile/", fd, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    setProfile(res.data.data);
    setLogoFile(null);
    setSaved(true);
  };

  if (!profile) return <div className="text-center py-5"><div className="spinner-border text-primary" /></div>;

  return (
    <div>
      <h4 className="fw-bold mb-1">Company Profile &amp; Settings</h4>
      <p className="text-muted small mb-4">Manage organization details, localization, and branches</p>
      {saved && <div className="alert alert-success py-2 small">Company profile updated.</div>}

      <form onSubmit={handleSave} className="r2s-card p-4 mb-4">
        <div className="row g-3">
          <div className="col-md-4">
            <label className="form-label small fw-medium">Company Name</label>
            <input className="form-control" value={profile.company_name} onChange={(e) => setProfile({ ...profile, company_name: e.target.value })} />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">Legal Company Name</label>
            <input className="form-control" value={profile.legal_company_name || ""} onChange={(e) => setProfile({ ...profile, legal_company_name: e.target.value })} />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">Company Phone</label>
            <PhoneInput value={profile.company_phone || ""} onChange={(val) => setProfile({ ...profile, company_phone: val })} />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">Timezone</label>
            <input className="form-control" value={profile.timezone} onChange={(e) => setProfile({ ...profile, timezone: e.target.value })} />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">Currency</label>
            <input className="form-control" value={profile.currency} onChange={(e) => setProfile({ ...profile, currency: e.target.value })} />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">Financial Year Start</label>
            <select className="form-select" value={profile.financial_year_start} onChange={(e) => setProfile({ ...profile, financial_year_start: e.target.value })}>
              <option value="April">April (India)</option>
              <option value="January">January</option>
            </select>
          </div>
          <div className="col-12">
            <label className="form-label small fw-medium">Registered Address</label>
            <textarea className="form-control" rows={2} value={profile.registered_address || ""} onChange={(e) => setProfile({ ...profile, registered_address: e.target.value })} />
          </div>
          <div className="col-12">
            <LogoUploader existingUrl={profile.company_logo} onFileValidated={setLogoFile} />
          </div>
        </div>
        <button type="submit" className="btn btn-primary mt-3">Save Profile</button>
      </form>

      <div className="r2s-card p-4">
        <h6 className="fw-bold mb-3">Company Branches</h6>
        <table className="table table-sm mb-0">
          <thead className="table-light">
            <tr><th>Code</th><th>Name</th><th>City</th><th>State</th><th>Head Office</th></tr>
          </thead>
          <tbody>
            {branches.map((b) => (
              <tr key={b.id}>
                <td className="small fw-semibold">{b.code}</td>
                <td className="small">{b.name}</td>
                <td className="small">{b.city || "—"}</td>
                <td className="small">{b.state || "—"}</td>
                <td className="small">{b.is_head_office ? "Yes" : "No"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
