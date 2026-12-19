import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

interface OrgNode {
  id: number;
  employee_code: string;
  full_name: string;
  department: string | null;
  designation: string | null;
  employment_status: string;
  children: OrgNode[];
}

const OrgNodeCard: React.FC<{ node: OrgNode; depth?: number }> = ({ node, depth = 0 }) => (
  <div style={{ marginLeft: depth > 0 ? 28 : 0 }} className="mb-2">
    <div className="r2s-card p-3 d-inline-flex align-items-center gap-3" style={{ minWidth: 320 }}>
      <div
        className="rounded-circle bg-primary text-white fw-bold d-flex align-items-center justify-content-center"
        style={{ width: 38, height: 38, flexShrink: 0 }}
      >
        {node.full_name[0]?.toUpperCase()}
      </div>
      <div className="flex-grow-1">
        <Link to={`/company/employees/${node.id}`} className="fw-semibold text-decoration-none d-block">
          {node.full_name}
        </Link>
        <div className="small text-muted">
          {node.designation || "No Designation"} · {node.department || "No Dept"}
        </div>
      </div>
      <StatusBadge status={node.employment_status} />
    </div>
    {node.children.length > 0 && (
      <div className="border-start border-2 border-primary-subtle ps-3 mt-2">
        {node.children.map((c) => (
          <OrgNodeCard key={c.id} node={c} depth={depth + 1} />
        ))}
      </div>
    )}
  </div>
);

export const OrgChartPage: React.FC = () => {
  const [tree, setTree] = useState<OrgNode[]>([]);

  useEffect(() => {
    api.get("/company/hr/employees/org-chart/").then((res) => setTree(res.data.data || []));
  }, []);

  return (
    <div>
      <h4 className="fw-bold mb-1">Organization Chart</h4>
      <p className="text-muted small mb-4">Live reporting hierarchy across your company</p>
      {tree.length === 0 ? (
        <div className="r2s-card p-4 text-muted small">No active employees found to build the org chart.</div>
      ) : (
        tree.map((root) => <OrgNodeCard key={root.id} node={root} />)
      )}
    </div>
  );
};
