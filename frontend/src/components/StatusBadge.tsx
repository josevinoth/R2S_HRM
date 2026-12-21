import React from "react";

const STATUS_MAP: Record<string, string> = {
  Active: "bg-success-subtle text-success border border-success-subtle",
  Paid: "bg-success-subtle text-success border border-success-subtle",
  Hired: "bg-success-subtle text-success border border-success-subtle",
  Joined: "bg-success-subtle text-success border border-success-subtle",
  "Offer Accepted": "bg-success-subtle text-success border border-success-subtle",
  Trial: "bg-info-subtle text-info-emphasis border border-info-subtle",
  Applied: "bg-info-subtle text-info-emphasis border border-info-subtle",
  Screening: "bg-info-subtle text-info-emphasis border border-info-subtle",
  Interview: "bg-primary-subtle text-primary border border-primary-subtle",
  Offered: "bg-primary-subtle text-primary border border-primary-subtle",
  Pending: "bg-warning-subtle text-warning-emphasis border border-warning-subtle",
  "Offer On Hold": "bg-warning-subtle text-warning-emphasis border border-warning-subtle",
  Issued: "bg-primary-subtle text-primary border border-primary-subtle",
  Suspended: "bg-danger-subtle text-danger border border-danger-subtle",
  Expired: "bg-danger-subtle text-danger border border-danger-subtle",
  Rejected: "bg-danger-subtle text-danger border border-danger-subtle",
  "Offer Rejected": "bg-danger-subtle text-danger border border-danger-subtle",
  "Offer Declined": "bg-danger-subtle text-danger border border-danger-subtle",
  "No Show": "bg-danger-subtle text-danger border border-danger-subtle",
  Inactive: "bg-secondary-subtle text-secondary border border-secondary-subtle",
  Cancelled: "bg-secondary-subtle text-secondary border border-secondary-subtle",
  "Offer Withdrawn": "bg-secondary-subtle text-secondary border border-secondary-subtle",
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const cls = STATUS_MAP[status] || "bg-secondary-subtle text-secondary";
  return <span className={`badge rounded-pill px-2 py-1 fw-medium ${cls}`}>{status}</span>;
};
