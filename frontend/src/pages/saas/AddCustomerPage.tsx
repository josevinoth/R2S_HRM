import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import api from "../../services/api";
import { SubscriptionPlan } from "../../types";
import { LogoUploader } from "../../components/LogoUploader";
import { PhoneInput } from "../../components/PhoneInput";

export const AddCustomerPage: React.FC = () => {
  const navigate = useNavigate();
  const [plans, setPlans] = useState<SubscriptionPlan[]>([]);
  const [logoFile, setLogoFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const { register, handleSubmit, setValue, watch, formState: { isSubmitting } } = useForm({
    defaultValues: {
      company_name: "",
      legal_company_name: "",
      company_email: "",
      company_phone: "",
      registered_address: "",
      country: "India",
      state: "",
      city: "",
      pincode: "",
      plan_id: 1,
      billing_cycle: "Monthly",
      employee_limit: 500,
      start_as_trial: false,
      activate_immediately: true,
      admin_first_name: "",
      admin_last_name: "",
      admin_email: "",
      admin_password: "",
    },
  });

  useEffect(() => {
    api.get("/saas/plans/").then((res) => setPlans(res.data.results || []));
  }, []);

  const onSubmit = async (data: any) => {
    setError("");
    try {
      const fd = new FormData();
      Object.entries(data).forEach(([k, v]) => {
        if (v !== undefined && v !== null) {
          fd.append(k, String(v));
        }
      });
      if (logoFile) {
        fd.append("company_logo", logoFile);
      }
      const res = await api.post("/saas/tenants/", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      navigate(`/saas/customers/${res.data.tenant.id}`);
    } catch (err: any) {
      const details = err.response?.data?.error?.details;
      const logoErr = details?.company_logo?.[0];
      setError(logoErr || err.response?.data?.error?.message || "Failed to register customer.");
    }
  };

  return (
    <div style={{ maxWidth: 900 }}>
      <h4 className="fw-bold mb-1">Register New Customer Company</h4>
      <p className="text-muted small mb-4">Provisions tenant, subscription, and initial Company Admin</p>

      {error && <div className="alert alert-danger">{error}</div>}

      <form onSubmit={handleSubmit(onSubmit)} className="r2s-card p-4">
        <h6 className="fw-bold text-primary mb-3">1. Company Information</h6>
        <div className="row g-3 mb-4">
          <div className="col-md-6">
            <label className="form-label small fw-medium">Company Name *</label>
            <input className="form-control" required {...register("company_name")} />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-medium">Legal Company Name</label>
            <input className="form-control" {...register("legal_company_name")} />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-medium">Company Email *</label>
            <input type="email" className="form-control" required {...register("company_email")} />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-medium">Phone</label>
            <PhoneInput value={watch("company_phone") || ""} onChange={(val) => setValue("company_phone", val)} />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">City</label>
            <input className="form-control" {...register("city")} />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">State</label>
            <input className="form-control" {...register("state")} />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">Pincode</label>
            <input className="form-control" {...register("pincode")} />
          </div>
          <div className="col-12">
            <LogoUploader onFileValidated={setLogoFile} />
          </div>
        </div>

        <h6 className="fw-bold text-primary mb-3">2. Subscription &amp; Capacity</h6>
        <div className="row g-3 mb-4">
          <div className="col-md-4">
            <label className="form-label small fw-medium">Subscription Plan *</label>
            <select className="form-select" {...register("plan_id")}>
              {plans.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.plan_name} (₹{p.monthly_price_per_employee}/emp)
                </option>
              ))}
            </select>
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">Billing Cycle</label>
            <select className="form-select" {...register("billing_cycle")}>
              <option value="Monthly">Monthly</option>
              <option value="Annual">Annual</option>
            </select>
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">Employee Limit</label>
            <input type="number" className="form-control" min={1} {...register("employee_limit")} />
          </div>
          <div className="col-12 d-flex gap-4">
            <div className="form-check">
              <input type="checkbox" className="form-check-input" id="trialCheck" {...register("start_as_trial")} />
              <label className="form-check-label small" htmlFor="trialCheck">Start as Trial</label>
            </div>
            <div className="form-check">
              <input type="checkbox" className="form-check-input" id="actCheck" {...register("activate_immediately")} />
              <label className="form-check-label small" htmlFor="actCheck">Activate Tenant Immediately</label>
            </div>
          </div>
        </div>

        <h6 className="fw-bold text-primary mb-3">3. Initial Company Admin</h6>
        <div className="row g-3 mb-4">
          <div className="col-md-6">
            <label className="form-label small fw-medium">First Name *</label>
            <input className="form-control" required {...register("admin_first_name")} />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-medium">Last Name</label>
            <input className="form-control" {...register("admin_last_name")} />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-medium">Admin Email *</label>
            <input type="email" className="form-control" required {...register("admin_email")} />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-medium">Initial Password (optional — sends activation if blank)</label>
            <input type="password" className="form-control" {...register("admin_password")} />
          </div>
        </div>

        <div className="d-flex gap-2">
          <button type="submit" disabled={isSubmitting} className="btn btn-primary px-4">
            {isSubmitting ? "Provisioning..." : "Create Customer Tenant"}
          </button>
          <button type="button" onClick={() => navigate("/saas/customers")} className="btn btn-outline-secondary">
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
};
