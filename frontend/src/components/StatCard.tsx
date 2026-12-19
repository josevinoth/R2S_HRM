import React from "react";

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ReactNode;
  accentClass?: string;
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  subtitle,
  icon,
  accentClass = "bg-primary-subtle text-primary",
}) => (
  <div className="r2s-stat-card h-100">
    <div className="d-flex justify-content-between align-items-start">
      <div>
        <div className="text-muted small fw-medium mb-1">{title}</div>
        <div className="fs-4 fw-bold text-dark">{value}</div>
        {subtitle && <div className="text-muted small mt-1">{subtitle}</div>}
      </div>
      <div className={`p-2 rounded-3 ${accentClass}`}>{icon}</div>
    </div>
  </div>
);
