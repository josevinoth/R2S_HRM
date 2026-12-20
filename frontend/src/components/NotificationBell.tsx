import React, { useCallback, useEffect, useRef, useState } from "react";
import { Bell, CheckCheck } from "lucide-react";
import api from "../services/api";

interface NotifItem {
  id: number;
  title: string;
  message: string;
  category: string;
  is_read: boolean;
  created_at: string;
}

export const NotificationBell: React.FC<{ mode: "superadmin" | "company" }> = ({ mode }) => {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState<NotifItem[]>([]);
  const containerRef = useRef<HTMLDivElement>(null);
  const base = mode === "superadmin" ? "/saas/notifications" : "/company/notifications";

  const load = useCallback(async () => {
    try {
      const res = await api.get(`${base}/`);
      setItems(res.data.results || []);
    } catch {
      // Ignore silent background poll failures
    }
  }, [base]);

  useEffect(() => {
    load();
    const timer = setInterval(load, 60000);
    return () => clearInterval(timer);
  }, [load]);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  const markRead = async (id: number) => {
    await api.post(`${base}/${id}/read/`, {});
    setItems((prev) => prev.map((it) => (it.id === id ? { ...it, is_read: true } : it)));
  };

  const markAllRead = async () => {
    await api.post(`${base}/mark-all-read/`, {});
    setItems((prev) => prev.map((it) => ({ ...it, is_read: true })));
  };

  const unread = items.filter((i) => !i.is_read).length;

  return (
    <div className="position-relative" ref={containerRef}>
      <button
        type="button"
        onClick={() => {
          setOpen((v) => !v);
          if (!open) load();
        }}
        className="r2s-theme-toggle position-relative"
        aria-label="Notifications"
        title="Notifications"
      >
        <Bell size={16} />
        {unread > 0 && (
          <span
            className="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger"
            style={{ fontSize: "0.65rem" }}
          >
            {unread > 99 ? "99+" : unread}
          </span>
        )}
      </button>

      {open && (
        <div
          className="card shadow-lg position-absolute end-0 mt-2"
          style={{ width: 340, maxHeight: 420, zIndex: 1080 }}
        >
          <div className="card-header d-flex justify-content-between align-items-center py-2 px-3">
            <span className="fw-bold small">Notifications ({unread} unread)</span>
            {unread > 0 && (
              <button
                type="button"
                className="btn btn-link btn-sm p-0 text-decoration-none d-flex align-items-center gap-1"
                onClick={markAllRead}
              >
                <CheckCheck size={14} /> Mark all read
              </button>
            )}
          </div>
          <div className="list-group list-group-flush overflow-auto" style={{ maxHeight: 350 }}>
            {items.map((n) => (
              <button
                key={n.id}
                type="button"
                onClick={() => !n.is_read && markRead(n.id)}
                className={`list-group-item list-group-item-action text-start py-2 px-3 ${
                  !n.is_read ? "bg-primary-subtle bg-opacity-25" : ""
                }`}
              >
                <div className="d-flex justify-content-between align-items-start gap-2">
                  <div className="small fw-semibold">{n.title}</div>
                  {!n.is_read && <span className="badge bg-primary rounded-pill" style={{ fontSize: "0.6rem" }}>New</span>}
                </div>
                <div className="text-muted mt-1" style={{ fontSize: "0.78rem" }}>
                  {n.message}
                </div>
                <div className="text-muted mt-1" style={{ fontSize: "0.7rem" }}>
                  {new Date(n.created_at).toLocaleString()}
                </div>
              </button>
            ))}
            {items.length === 0 && (
              <div className="text-center text-muted small py-4">No notifications yet.</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
