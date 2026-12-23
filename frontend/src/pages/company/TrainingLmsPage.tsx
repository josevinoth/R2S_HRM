import React, { useCallback, useEffect, useState } from "react";
import { Award, BookOpen, Plus, Trash2, UserPlus } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../../components/StatusBadge";

export const TrainingLmsPage: React.FC<{ mode?: "admin" | "ess" }> = ({ mode = "admin" }) => {
  const { hasPermission } = useAuth();
  const isEssMode = mode === "ess";
  const canManageCourses = !isEssMode && hasPermission("manage_company_settings");
  const canEnroll = !isEssMode && hasPermission("edit_employee");

  const [tab, setTab] = useState<"courses" | "enrollments">(isEssMode ? "enrollments" : "courses");
  const [courses, setCourses] = useState<any[]>([]);
  const [enrollments, setEnrollments] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const [courseForm, setCourseForm] = useState({
    code: "",
    title: "",
    category: "Technical",
    delivery_mode: "Self-Paced",
    instructor: "",
    duration_hours: "4.00",
    certification_name: "",
    is_mandatory: false,
    description: "",
  });

  const [enrollForm, setEnrollForm] = useState({
    course: "",
    employee: "",
    due_date: "",
    notes: "",
  });

  const loadAll = useCallback(async () => {
    try {
      const calls: Promise<any>[] = [
        api.get("/company/enablement/courses/"),
        api.get("/company/enablement/enrollments/"),
      ];
      if (canEnroll) {
        calls.push(api.get("/company/hr/employees/"));
      }
      const [cRes, eRes, empRes] = await Promise.all(calls);
      setCourses(cRes.data.results || []);
      setEnrollments(eRes.data.results || []);
      setEmployees(empRes ? empRes.data.results || [] : []);
    } catch {
      setErr("Failed to load LMS data.");
    }
  }, [canEnroll]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateCourse = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.post("/company/enablement/courses/", courseForm);
      setMsg("Training course created.");
      setCourseForm({
        code: "",
        title: "",
        category: "Technical",
        delivery_mode: "Self-Paced",
        instructor: "",
        duration_hours: "4.00",
        certification_name: "",
        is_mandatory: false,
        description: "",
      });
      await loadAll();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to create course.");
    }
  };

  const handleDeleteCourse = async (id: number) => {
    setMsg("");
    setErr("");
    try {
      await api.delete(`/company/enablement/courses/${id}/`);
      setMsg("Course deleted.");
      await loadAll();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Cannot delete course with linked enrollments.");
    }
  };

  const handleEnroll = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.post("/company/enablement/enrollments/", {
        ...enrollForm,
        course: Number(enrollForm.course),
        employee: Number(enrollForm.employee),
        due_date: enrollForm.due_date || null,
      });
      setMsg("Employee enrolled in training.");
      setEnrollForm({ course: "", employee: "", due_date: "", notes: "" });
      await loadAll();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Enrollment failed.");
    }
  };

  const updateProgress = async (id: number, progress: number) => {
    setMsg("");
    setErr("");
    try {
      await api.post(`/company/enablement/enrollments/${id}/update-progress/`, { progress_percent: progress });
      setMsg(progress >= 100 ? "Course marked Completed and certificate issued." : `Progress updated to ${progress}%.`);
      await loadAll();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Progress update failed.");
    }
  };

  return (
    <div>
      <div className="mb-4">
        <h4 className="fw-bold mb-1">{isEssMode ? "My Training & Certifications" : "Learning & Certifications (LMS Admin)"}</h4>
        <p className="text-muted small mb-0">
          {isEssMode
            ? "Complete assigned courses, update progress, and download completion certificates"
            : "Manage corporate training programs, enrollments, and certifications"}
        </p>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <ul className="nav nav-tabs mb-3">
        <li className="nav-item">
          <button className={`nav-link ${tab === "enrollments" ? "active fw-semibold" : ""}`} onClick={() => setTab("enrollments")}>
            <Award size={15} className="me-1" /> {isEssMode ? `My Courses & Certs (${enrollments.length})` : `Enrollments & Certificates (${enrollments.length})`}
          </button>
        </li>
        <li className="nav-item">
          <button className={`nav-link ${tab === "courses" ? "active fw-semibold" : ""}`} onClick={() => setTab("courses")}>
            <BookOpen size={15} className="me-1" /> Course Catalog ({courses.length})
          </button>
        </li>
      </ul>

      {tab === "courses" && (
        <div className="row g-4">
          {canManageCourses && (
            <div className="col-lg-4">
              <form onSubmit={handleCreateCourse} className="r2s-card p-3">
              <h6 className="fw-bold mb-3">Add Training Course</h6>
              <div className="row g-2">
                <div className="col-5">
                  <input className="form-control form-control-sm" placeholder="Code *" required value={courseForm.code} onChange={(e) => setCourseForm({ ...courseForm, code: e.target.value })} />
                </div>
                <div className="col-7">
                  <input className="form-control form-control-sm" placeholder="Course Title *" required value={courseForm.title} onChange={(e) => setCourseForm({ ...courseForm, title: e.target.value })} />
                </div>
                <div className="col-6">
                  <select className="form-select form-select-sm" value={courseForm.category} onChange={(e) => setCourseForm({ ...courseForm, category: e.target.value })}>
                    {["Technical", "Compliance", "Leadership", "Safety", "Onboarding", "Domain"].map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
                <div className="col-6">
                  <select className="form-select form-select-sm" value={courseForm.delivery_mode} onChange={(e) => setCourseForm({ ...courseForm, delivery_mode: e.target.value })}>
                    {["Self-Paced", "Instructor-Led", "Workshop", "Certification"].map((m) => (
                      <option key={m} value={m}>{m}</option>
                    ))}
                  </select>
                </div>
                <div className="col-7">
                  <input className="form-control form-control-sm" placeholder="Instructor" value={courseForm.instructor} onChange={(e) => setCourseForm({ ...courseForm, instructor: e.target.value })} />
                </div>
                <div className="col-5">
                  <input type="number" step="0.5" className="form-control form-control-sm" placeholder="Hours" value={courseForm.duration_hours} onChange={(e) => setCourseForm({ ...courseForm, duration_hours: e.target.value })} />
                </div>
                <div className="col-12">
                  <input className="form-control form-control-sm" placeholder="Certification Name (Optional)" value={courseForm.certification_name} onChange={(e) => setCourseForm({ ...courseForm, certification_name: e.target.value })} />
                </div>
                <div className="col-12">
                  <div className="form-check small">
                    <input id="mandatoryCheck" type="checkbox" className="form-check-input" checked={courseForm.is_mandatory} onChange={(e) => setCourseForm({ ...courseForm, is_mandatory: e.target.checked })} />
                    <label htmlFor="mandatoryCheck" className="form-check-label">Mandatory Compliance Training</label>
                  </div>
                </div>
                <div className="col-12">
                  <textarea className="form-control form-control-sm" rows={2} placeholder="Course Description" value={courseForm.description} onChange={(e) => setCourseForm({ ...courseForm, description: e.target.value })} />
                </div>
                <div className="col-12">
                  <button type="submit" className="btn btn-sm btn-primary w-100">
                    <Plus size={15} className="me-1" /> Create Course
                  </button>
                </div>
              </div>
            </form>
            </div>
          )}

          <div className={canManageCourses ? "col-lg-8" : "col-12"}>
            <div className="r2s-card p-3">
              <table className="table table-sm align-middle mb-0">
                <thead className="table-light">
                  <tr>
                    <th>Code</th>
                    <th>Course</th>
                    <th>Category</th>
                    <th>Hours</th>
                    <th>Enrolled</th>
                    {canManageCourses && <th className="text-end">Actions</th>}
                  </tr>
                </thead>
                <tbody>
                  {courses.map((c) => (
                    <tr key={c.id}>
                      <td className="small fw-semibold">{c.code}</td>
                      <td>
                        <div className="small fw-semibold">{c.title}</div>
                        <div className="text-muted" style={{ fontSize: "0.75rem" }}>
                          {c.delivery_mode}{c.certification_name ? ` · Cert: ${c.certification_name}` : ""}
                        </div>
                      </td>
                      <td>
                        <span className="badge bg-info-subtle text-info">{c.category}</span>
                        {c.is_mandatory && <span className="badge bg-warning-subtle text-warning ms-1">Mandatory</span>}
                      </td>
                      <td className="small">{c.duration_hours}h</td>
                      <td className="small">{c.enrollment_count ?? 0}</td>
                      {canManageCourses && (
                        <td className="text-end">
                          <button className="btn btn-sm btn-outline-danger" onClick={() => handleDeleteCourse(c.id)} title="Delete Course">
                            <Trash2 size={14} />
                          </button>
                        </td>
                      )}
                    </tr>
                  ))}
                  {courses.length === 0 && (
                    <tr><td colSpan={canManageCourses ? 6 : 5} className="text-center py-4 text-muted small">No courses added yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === "enrollments" && (
        <div className="row g-4">
          {canEnroll && (
            <div className="col-lg-4">
              <form onSubmit={handleEnroll} className="r2s-card p-3">
              <h6 className="fw-bold mb-3">Enroll Employee</h6>
              <div className="row g-2">
                <div className="col-12">
                  <select className="form-select form-select-sm" required value={enrollForm.course} onChange={(e) => setEnrollForm({ ...enrollForm, course: e.target.value })}>
                    <option value="">Select Course *</option>
                    {courses.map((c) => (
                      <option key={c.id} value={c.id}>{c.code} - {c.title}</option>
                    ))}
                  </select>
                </div>
                <div className="col-12">
                  <select className="form-select form-select-sm" required value={enrollForm.employee} onChange={(e) => setEnrollForm({ ...enrollForm, employee: e.target.value })}>
                    <option value="">Select Employee *</option>
                    {employees.map((emp) => (
                      <option key={emp.id} value={emp.id}>{emp.employee_code} - {emp.full_name}</option>
                    ))}
                  </select>
                </div>
                <div className="col-12">
                  <label className="form-label small mb-1">Due Date (Optional)</label>
                  <input type="date" className="form-control form-control-sm" value={enrollForm.due_date} onChange={(e) => setEnrollForm({ ...enrollForm, due_date: e.target.value })} />
                </div>
                <div className="col-12">
                  <button type="submit" className="btn btn-sm btn-primary w-100">
                    <UserPlus size={15} className="me-1" /> Enroll Learner
                  </button>
                </div>
              </div>
            </form>
            </div>
          )}

          <div className={canEnroll ? "col-lg-8" : "col-12"}>
            <div className="r2s-card p-3">
              <table className="table table-sm align-middle mb-0">
                <thead className="table-light">
                  <tr>
                    <th>Employee</th>
                    <th>Course</th>
                    <th>Progress</th>
                    <th>Status</th>
                    <th>Certificate #</th>
                    <th className="text-end">Update</th>
                  </tr>
                </thead>
                <tbody>
                  {enrollments.map((enr) => (
                    <tr key={enr.id}>
                      <td className="small">
                        <div className="fw-semibold">{enr.employee_name}</div>
                        <div className="text-muted" style={{ fontSize: "0.75rem" }}>{enr.employee_code}</div>
                      </td>
                      <td className="small">{enr.course_title}</td>
                      <td style={{ minWidth: 110 }}>
                        <div className="progress" style={{ height: 6 }}>
                          <div className="progress-bar" style={{ width: `${enr.progress_percent}%` }} />
                        </div>
                        <small className="text-muted">{enr.progress_percent}%</small>
                      </td>
                      <td><StatusBadge status={enr.status} /></td>
                      <td className="small font-monospace">{enr.certificate_number || "—"}</td>
                      <td className="text-end">
                        {enr.status !== "Completed" && (
                          <div className="btn-group btn-group-sm">
                            <button className="btn btn-outline-primary" onClick={() => updateProgress(enr.id, 50)}>50%</button>
                            <button className="btn btn-outline-success" onClick={() => updateProgress(enr.id, 100)}>Complete</button>
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                  {enrollments.length === 0 && (
                    <tr><td colSpan={6} className="text-center py-4 text-muted small">No training enrollments yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
