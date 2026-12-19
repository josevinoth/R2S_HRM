import React, { useEffect, useState } from "react";
import api from "../../services/api";

export const AccountSettingsPage: React.FC = () => {
  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [history, setHistory] = useState<any[]>([]);

  useEffect(() => {
    api.get("/auth/login-history/").then((res) => setHistory(res.data.results || []));
  }, []);

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const res = await api.post("/auth/change-password/", {
        old_password: oldPassword,
        new_password: newPassword,
      });
      setMsg(res.data.message);
      setOldPassword("");
      setNewPassword("");
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to change password.");
    }
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Account Settings</h4>
      <p className="text-muted small mb-4">Security, password management, and recent login activity</p>

      <div className="row g-4">
        <div className="col-lg-5">
          <form onSubmit={handleChangePassword} className="r2s-card p-4">
            <h6 className="fw-bold mb-3">Change Password</h6>
            {msg && <div className="alert alert-success py-2 small">{msg}</div>}
            {err && <div className="alert alert-danger py-2 small">{err}</div>}
            <div className="mb-3">
              <label className="form-label small fw-medium">Current Password</label>
              <input type="password" required className="form-control" value={oldPassword} onChange={(e) => setOldPassword(e.target.value)} />
            </div>
            <div className="mb-3">
              <label className="form-label small fw-medium">New Password</label>
              <input type="password" required minLength={8} className="form-control" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
            </div>
            <button type="submit" className="btn btn-primary">Update Password</button>
          </form>
        </div>

        <div className="col-lg-7">
          <div className="r2s-card p-4">
            <h6 className="fw-bold mb-3">Login History</h6>
            <table className="table table-sm mb-0">
              <thead className="table-light">
                <tr><th>Time</th><th>IP Address</th><th>Result</th></tr>
              </thead>
              <tbody>
                {history.slice(0, 10).map((h) => (
                  <tr key={h.id}>
                    <td className="small">{new Date(h.timestamp).toLocaleString()}</td>
                    <td className="small text-muted">{h.ip_address || "—"}</td>
                    <td className="small">{h.success ? "Success" : h.failure_reason || "Failed"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
