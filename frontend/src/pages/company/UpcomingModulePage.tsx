import React from "react";
import { Clock } from "lucide-react";

export const UpcomingModulePage: React.FC<{ title: string; phase: string; description: string }> = ({
  title,
  phase,
  description,
}) => (
  <div className="r2s-card p-5 text-center" style={{ maxWidth: 640, margin: "2rem auto" }}>
    <div className="d-inline-flex p-3 rounded-circle bg-primary-subtle text-primary mb-3">
      <Clock size={32} />
    </div>
    <span className="badge bg-info-subtle text-info-emphasis mb-2">{phase} · Upcoming</span>
    <h4 className="fw-bold mb-2">{title}</h4>
    <p className="text-muted mb-0">{description}</p>
  </div>
);
