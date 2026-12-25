import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../../components/StatusBadge";

export const AnnouncementsPoliciesPage: React.FC<{ mode?: "admin" | "ess" }> = ({ mode = "admin" }) => {
  const { hasPermission } = useAuth();
  const isEssMode = mode === "ess";
  const canPublish = !isEssMode && hasPermission("manage_company_settings");

  const [announcements, setAnnouncements] = useState<any[]>([]);
  const [policies, setPolicies] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
  const [annForm, setAnnForm] = useState({ title: "", content: "", priority: "Info" });
  const [polForm, setPolForm] = useState({ title: "", code: "", version: "1.0", category: "HR Policy", content: "" });

  const load = () => {
    api.get("/company/enterprise/announcements/").then((res) => setAnnouncements(res.data.results || []));
    api.get("/company/enterprise/policies/").then((res) => setPolicies(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const postAnnouncement = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/enterprise/announcements/", annForm);
    setAnnForm({ title: "", content: "", priority: "Info" });
    load();
  };

  const createPolicy = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/enterprise/policies/", polForm);
    setPolForm({ title: "", code: "", version: "1.0", category: "HR Policy", content: "" });
    load();
  };

  const acknowledge = async (id: number) => {
    try {
      await api.post(`/company/enterprise/policies/${id}/acknowledge/`);
      setMsg("Policy acknowledged.");
      load();
    } catch (err: any) {
      setMsg(err.response?.data?.error?.message || "Acknowledgement failed.");
    }
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">
        {isEssMode ? "Company Noticeboard & Policies" : "Announcements & Company Policies (HR Admin)"}
      </h4>
      <p className="text-muted small mb-4">
        {isEssMode
          ? "Read company announcements and acknowledge HR policies"
          : "Broadcast company updates and track employee policy acknowledgements"}
      </p>
      {msg && <div className="alert alert-info py-2 small">{msg}</div>}

      <div className="row g-4">
        <div className="col-lg-6">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">Noticeboard &amp; Announcements</h6>
            {canPublish && (
              <form onSubmit={postAnnouncement} className="mb-3">
                <div className="row g-2 mb-2">
                  <div className="col-8"><input className="form-control form-control-sm" placeholder="Announcement Title *" required value={annForm.title} onChange={(e) => setAnnForm({ ...annForm, title: e.target.value })} /></div>
                  <div className="col-4">
                    <select className="form-select form-select-sm" value={annForm.priority} onChange={(e) => setAnnForm({ ...annForm, priority: e.target.value })}>
                      <option value="Info">Info</option>
                      <option value="Important">Important</option>
                      <option value="Urgent">Urgent</option>
                    </select>
                  </div>
                </div>
                <textarea rows={2} className="form-control form-control-sm mb-2" placeholder="Message *" required value={annForm.content} onChange={(e) => setAnnForm({ ...annForm, content: e.target.value })} />
                <button type="submit" className="btn btn-sm btn-primary">Publish</button>
              </form>
            )}
            {announcements.map((a) => (
              <div key={a.id} className="border-top pt-2 mt-2 small">
                <div className="d-flex justify-content-between">
                  <strong>{a.title}</strong>
                  <StatusBadge status={a.priority === "Urgent" ? "Suspended" : a.priority === "Important" ? "Pending" : "Active"} />
                </div>
                <div className="text-muted">{a.content}</div>
              </div>
            ))}
            {announcements.length === 0 && <div className="text-muted small">No announcements posted yet.</div>}
          </div>
        </div>

        <div className="col-lg-6">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">HR Policies &amp; Handbooks</h6>
            {canPublish && (
              <form onSubmit={createPolicy} className="mb-3">
                <div className="row g-2 mb-2">
                  <div className="col-6"><input className="form-control form-control-sm" placeholder="Policy Title *" required value={polForm.title} onChange={(e) => setPolForm({ ...polForm, title: e.target.value })} /></div>
                  <div className="col-3"><input className="form-control form-control-sm" placeholder="Code *" required value={polForm.code} onChange={(e) => setPolForm({ ...polForm, code: e.target.value.toUpperCase() })} /></div>
                  <div className="col-3"><input className="form-control form-control-sm" placeholder="Ver" value={polForm.version} onChange={(e) => setPolForm({ ...polForm, version: e.target.value })} /></div>
                </div>
                <textarea rows={2} className="form-control form-control-sm mb-2" placeholder="Policy summary / content *" required value={polForm.content} onChange={(e) => setPolForm({ ...polForm, content: e.target.value })} />
                <button type="submit" className="btn btn-sm btn-primary">Publish Policy</button>
              </form>
            )}
            {policies.map((p) => (
              <div key={p.id} className="border-top pt-2 mt-2 d-flex justify-content-between align-items-center small">
                <div>
                  <strong>{p.title}</strong> <span className="text-muted">({p.code} v{p.version})</span>
                  <div className="text-muted">{p.acknowledgement_count} acknowledgement(s)</div>
                </div>
                <button onClick={() => acknowledge(p.id)} className="btn btn-sm btn-outline-success">Acknowledge</button>
              </div>
            ))}
            {policies.length === 0 && <div className="text-muted small">No policies published yet.</div>}
          </div>
        </div>
      </div>
    </div>
  );
};
