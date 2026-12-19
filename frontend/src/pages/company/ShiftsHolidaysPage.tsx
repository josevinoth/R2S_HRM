import React, { useEffect, useState } from "react";
import api from "../../services/api";

export const ShiftsHolidaysPage: React.FC = () => {
  const [shifts, setShifts] = useState<any[]>([]);
  const [holidays, setHolidays] = useState<any[]>([]);
  const [shiftForm, setShiftForm] = useState({
    name: "", code: "", start_time: "09:30", end_time: "18:30", grace_minutes: 15, is_default: false,
  });
  const [holForm, setHolForm] = useState({ name: "", date: "", holiday_type: "Company" });

  const load = () => {
    api.get("/company/time/shifts/").then((res) => setShifts(res.data.results || []));
    api.get("/company/time/holidays/").then((res) => setHolidays(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const createShift = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/time/shifts/", {
      ...shiftForm,
      weekly_off_days: ["Saturday", "Sunday"],
    });
    setShiftForm({ name: "", code: "", start_time: "09:30", end_time: "18:30", grace_minutes: 15, is_default: false });
    load();
  };

  const createHoliday = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/time/holidays/", holForm);
    setHolForm({ name: "", date: "", holiday_type: "Company" });
    load();
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Shifts &amp; Holiday Calendar</h4>
      <p className="text-muted small mb-4">Configure work shifts, grace periods, and company holidays</p>

      <div className="row g-4">
        <div className="col-lg-6">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">Work Shifts</h6>
            <form onSubmit={createShift} className="row g-2 mb-3">
              <div className="col-4"><input className="form-control form-control-sm" placeholder="Shift Name" required value={shiftForm.name} onChange={(e) => setShiftForm({ ...shiftForm, name: e.target.value })} /></div>
              <div className="col-2"><input className="form-control form-control-sm" placeholder="Code" required value={shiftForm.code} onChange={(e) => setShiftForm({ ...shiftForm, code: e.target.value.toUpperCase() })} /></div>
              <div className="col-3"><input type="time" className="form-control form-control-sm" value={shiftForm.start_time} onChange={(e) => setShiftForm({ ...shiftForm, start_time: e.target.value })} /></div>
              <div className="col-3"><input type="time" className="form-control form-control-sm" value={shiftForm.end_time} onChange={(e) => setShiftForm({ ...shiftForm, end_time: e.target.value })} /></div>
              <div className="col-6 d-flex align-items-center">
                <div className="form-check">
                  <input type="checkbox" className="form-check-input" id="defShift" checked={shiftForm.is_default} onChange={(e) => setShiftForm({ ...shiftForm, is_default: e.target.checked })} />
                  <label className="form-check-label small" htmlFor="defShift">Default Shift</label>
                </div>
              </div>
              <div className="col-6"><button type="submit" className="btn btn-sm btn-primary w-100">Add Shift</button></div>
            </form>
            <table className="table table-sm mb-0">
              <thead className="table-light"><tr><th>Code</th><th>Name</th><th>Timing</th><th>Grace</th></tr></thead>
              <tbody>
                {shifts.map((s) => (
                  <tr key={s.id}>
                    <td className="small fw-semibold">{s.code}</td>
                    <td className="small">{s.name} {s.is_default && <span className="badge bg-primary-subtle text-primary">Default</span>}</td>
                    <td className="small">{s.start_time} – {s.end_time}</td>
                    <td className="small">{s.grace_minutes}m</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="col-lg-6">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">Holiday Calendar</h6>
            <form onSubmit={createHoliday} className="row g-2 mb-3">
              <div className="col-4"><input className="form-control form-control-sm" placeholder="Holiday Name" required value={holForm.name} onChange={(e) => setHolForm({ ...holForm, name: e.target.value })} /></div>
              <div className="col-3"><input type="date" className="form-control form-control-sm" required value={holForm.date} onChange={(e) => setHolForm({ ...holForm, date: e.target.value })} /></div>
              <div className="col-3">
                <select className="form-select form-select-sm" value={holForm.holiday_type} onChange={(e) => setHolForm({ ...holForm, holiday_type: e.target.value })}>
                  <option value="National">National</option>
                  <option value="Regional">Regional</option>
                  <option value="Company">Company</option>
                </select>
              </div>
              <div className="col-2"><button type="submit" className="btn btn-sm btn-primary w-100">Add</button></div>
            </form>
            <table className="table table-sm mb-0">
              <thead className="table-light"><tr><th>Date</th><th>Holiday</th><th>Type</th></tr></thead>
              <tbody>
                {holidays.map((h) => (
                  <tr key={h.id}>
                    <td className="small">{h.date}</td>
                    <td className="small fw-medium">{h.name}</td>
                    <td className="small">{h.holiday_type}</td>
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
