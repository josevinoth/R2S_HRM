import React from "react";

const STATUS_MAP: Record<string, string> = {
  Active: "bg-success-subtle text-success border border-success-subtle",
  Paid: "bg-success-subtle text-success border border-success-subtle",
  Trial: "bg-info-subtle text-info-emphasis border border-info-subtle",
  Pending: "bg-warning-subtle text-warning-emphasis border border-warning-subtle",
  Issued: "bg-primary-subtle text-primary border border-primary-subtle",
  Suspended: "bg-danger-subtle text-danger border border-danger-subtle",
  Expired: "bg-danger-subtle text-danger border border-danger-subtle",
  Inactive: "bg-secondary-subtle text-secondary border border-secondary-subtle",
  Cancelled: "bg-secondary-subtle text-secondary border border-secondary-subtle",
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const cls = STATUS_MAP[status] || "bg-secondary-subtle text-secondary";
  return <span className={`badge rounded-pill px-2 py-1 fw-medium ${cls}`}>{status}</span>;
};
