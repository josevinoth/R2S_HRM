import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./contexts/AuthContext";
import { ThemeProvider } from "./contexts/ThemeContext";
import { ProtectedRoute } from "./routes/ProtectedRoute";
import { DashboardLayout } from "./layouts/DashboardLayout";

import { LoginPage } from "./pages/public/LoginPage";
import { ForgotPasswordPage } from "./pages/public/ForgotPasswordPage";
import { ResetPasswordPage } from "./pages/public/ResetPasswordPage";
import { ActivateAccountPage } from "./pages/public/ActivateAccountPage";

import { SaasDashboardPage } from "./pages/saas/SaasDashboardPage";
import { CustomerListPage } from "./pages/saas/CustomerListPage";
import { AddCustomerPage } from "./pages/saas/AddCustomerPage";
import { CustomerDetailsPage } from "./pages/saas/CustomerDetailsPage";
import { SubscriptionPlansPage } from "./pages/saas/SubscriptionPlansPage";
import { SubscriptionsPage } from "./pages/saas/SubscriptionsPage";
import { BillingPage } from "./pages/saas/BillingPage";
import { SaasUsersPage } from "./pages/saas/SaasUsersPage";
import { SystemHealthPage } from "./pages/saas/SystemHealthPage";
import { AuditLogsPage } from "./pages/saas/AuditLogsPage";
import { PlatformSettingsPage } from "./pages/saas/PlatformSettingsPage";
import { SaasSupportPage } from "./pages/saas/SaasSupportPage";

import { CompanyDashboardPage } from "./pages/company/CompanyDashboardPage";
import { CompanyProfilePage } from "./pages/company/CompanyProfilePage";
import { CompanyUsersPage } from "./pages/company/CompanyUsersPage";
import { CompanyRolesPage } from "./pages/company/CompanyRolesPage";
import { CompanySubscriptionPage } from "./pages/company/CompanySubscriptionPage";
import { AccountSettingsPage } from "./pages/company/AccountSettingsPage";
import { UpcomingModulePage } from "./pages/company/UpcomingModulePage";
import { EmployeeDirectoryPage } from "./pages/company/EmployeeDirectoryPage";
import { EmployeeProfilePage } from "./pages/company/EmployeeProfilePage";
import { OrganizationSetupPage } from "./pages/company/OrganizationSetupPage";
import { OrgChartPage } from "./pages/company/OrgChartPage";
import { EssPortalPage } from "./pages/company/EssPortalPage";
import { AttendanceDashboardPage } from "./pages/company/AttendanceDashboardPage";
import { ShiftsHolidaysPage } from "./pages/company/ShiftsHolidaysPage";
import { LeaveManagementPage } from "./pages/company/LeaveManagementPage";
import { PayrollDashboardPage } from "./pages/company/PayrollDashboardPage";
import { EmployeeCompensationPage } from "./pages/company/EmployeeCompensationPage";
import { StatutoryConfigPage } from "./pages/company/StatutoryConfigPage";
import { StatutoryReportsPage } from "./pages/company/StatutoryReportsPage";
import { MyPayslipsPage } from "./pages/company/MyPayslipsPage";
import { RecruitmentPage } from "./pages/company/RecruitmentPage";
import { PerformancePage } from "./pages/company/PerformancePage";
import { ExpensesPage } from "./pages/company/ExpensesPage";
import { HRReportsPage } from "./pages/company/HRReportsPage";
import { CompanySupportPage } from "./pages/company/CompanySupportPage";
import { AssetsPage } from "./pages/company/AssetsPage";
import { ExitOffboardingPage } from "./pages/company/ExitOffboardingPage";
import { AnnouncementsPoliciesPage } from "./pages/company/AnnouncementsPoliciesPage";

export const App: React.FC = () => (
  <ThemeProvider>
    <AuthProvider>
      <BrowserRouter>
      <Routes>
        {/* Public */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
        <Route path="/activate-account" element={<ActivateAccountPage />} />

        {/* SaaS Super Admin Portal */}
        <Route
          path="/saas"
          element={
            <ProtectedRoute requireSuperAdmin>
              <DashboardLayout mode="superadmin" />
            </ProtectedRoute>
          }
        >
          <Route index element={<Navigate to="dashboard" replace />} />
          <Route path="dashboard" element={<SaasDashboardPage />} />
          <Route path="customers" element={<CustomerListPage />} />
          <Route path="customers/new" element={<AddCustomerPage />} />
          <Route path="customers/:id" element={<CustomerDetailsPage />} />
          <Route path="plans" element={<SubscriptionPlansPage />} />
          <Route path="subscriptions" element={<SubscriptionsPage />} />
          <Route path="billing" element={<BillingPage />} />
          <Route path="users" element={<SaasUsersPage />} />
          <Route path="system-health" element={<SystemHealthPage />} />
          <Route path="audit-logs" element={<AuditLogsPage />} />
          <Route path="settings" element={<PlatformSettingsPage />} />
          <Route path="support" element={<SaasSupportPage />} />
        </Route>

        {/* Company Admin Portal */}
        <Route
          path="/company"
          element={
            <ProtectedRoute requireCompanyUser>
              <DashboardLayout mode="company" />
            </ProtectedRoute>
          }
        >
          <Route index element={<Navigate to="dashboard" replace />} />
          <Route path="dashboard" element={<CompanyDashboardPage />} />
          <Route path="employees" element={<EmployeeDirectoryPage />} />
          <Route path="employees/:id" element={<EmployeeProfilePage />} />
          <Route path="organization" element={<OrganizationSetupPage />} />
          <Route path="org-chart" element={<OrgChartPage />} />
          <Route path="attendance" element={<AttendanceDashboardPage />} />
          <Route path="shifts-holidays" element={<ShiftsHolidaysPage />} />
          <Route path="leaves" element={<LeaveManagementPage />} />
          <Route path="payroll" element={<PayrollDashboardPage />} />
          <Route path="payroll/compensation" element={<EmployeeCompensationPage />} />
          <Route path="payroll/statutory" element={<StatutoryConfigPage />} />
          <Route path="payroll/reports" element={<StatutoryReportsPage />} />
          <Route path="recruitment" element={<RecruitmentPage />} />
          <Route path="performance" element={<PerformancePage />} />
          <Route path="expenses" element={<ExpensesPage />} />
          <Route path="assets" element={<AssetsPage />} />
          <Route path="offboarding" element={<ExitOffboardingPage />} />
          <Route path="announcements" element={<AnnouncementsPoliciesPage />} />
          <Route path="reports" element={<HRReportsPage />} />
          <Route path="support" element={<CompanySupportPage />} />
          <Route path="my-payslips" element={<MyPayslipsPage />} />
          <Route path="my-profile" element={<EssPortalPage />} />
          <Route path="profile" element={<CompanyProfilePage />} />
          <Route path="users" element={<CompanyUsersPage />} />
          <Route path="roles" element={<CompanyRolesPage />} />
          <Route path="subscription" element={<CompanySubscriptionPage />} />
          <Route path="settings" element={<AccountSettingsPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
    </AuthProvider>
  </ThemeProvider>
);

export default App;
