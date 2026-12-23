import React, { useMemo, useState } from "react";
import { FileText, IndianRupee, Receipt, UserMinus } from "lucide-react";
import { useAuth } from "../../contexts/AuthContext";
import { HRLettersPage } from "./HRLettersPage";
import { ExpensesPage } from "./ExpensesPage";
import { LoansAdvancesPage } from "./LoansAdvancesPage";
import { ExitOffboardingPage } from "./ExitOffboardingPage";

type ReqTab = "letters" | "expenses" | "loans" | "exit";

export const MyRequestsPage: React.FC = () => {
  const { hasModule } = useAuth();

  const availableTabs = useMemo(() => {
    const items: Array<{ key: ReqTab; label: string; icon: React.ReactNode }> = [];
    if (hasModule("CORE_HR")) {
      items.push({ key: "letters", label: "HR Letters", icon: <FileText size={15} /> });
    }
    if (hasModule("EXPENSES")) {
      items.push({ key: "expenses", label: "Expense Claims", icon: <Receipt size={15} /> });
    }
    if (hasModule("PAYROLL")) {
      items.push({ key: "loans", label: "Loans & Advances", icon: <IndianRupee size={15} /> });
    }
    if (hasModule("OFFBOARDING")) {
      items.push({ key: "exit", label: "Resignation & Exit", icon: <UserMinus size={15} /> });
    }
    return items;
  }, [hasModule]);

  const [activeTab, setActiveTab] = useState<ReqTab>(() => availableTabs[0]?.key || "letters");
  const currentTab = availableTabs.some((t) => t.key === activeTab) ? activeTab : availableTabs[0]?.key;

  return (
    <div>
      <div className="mb-3 r2s-no-print">
        <h4 className="fw-bold mb-1">My Requests</h4>
        <p className="text-muted small mb-0">
          Submit and track your HR letters, expense reimbursements, salary advances, and exit requests
        </p>
      </div>

      {availableTabs.length === 0 ? (
        <div className="r2s-card p-4 text-muted small">
          No request modules are enabled on your company&apos;s subscription plan.
        </div>
      ) : (
        <>
          <ul className="nav nav-pills flex-wrap gap-2 mb-4 r2s-no-print">
            {availableTabs.map((t) => (
              <li className="nav-item" key={t.key}>
                <button
                  type="button"
                  onClick={() => setActiveTab(t.key)}
                  className={`nav-link btn-sm d-inline-flex align-items-center gap-2 ${
                    currentTab === t.key ? "active fw-semibold" : "border bg-body text-body"
                  }`}
                >
                  {t.icon}
                  <span>{t.label}</span>
                </button>
              </li>
            ))}
          </ul>

          {currentTab === "letters" && <HRLettersPage mode="ess" />}
          {currentTab === "expenses" && <ExpensesPage mode="ess" />}
          {currentTab === "loans" && <LoansAdvancesPage mode="ess" />}
          {currentTab === "exit" && <ExitOffboardingPage mode="ess" />}
        </>
      )}
    </div>
  );
};
