import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./contexts/AuthContext";
import { ThemeProvider } from "./contexts/ThemeContext";
import { ProtectedRoute } from "./routes/ProtectedRoute";
import { DashboardLayout } from "./layouts/DashboardLayout";

import { HomePage } from "./pages/public/HomePage";
import { LoginPage } from "./pages/public/LoginPage";
import { ForgotPasswordPage } from "./pages/public/ForgotPasswordPage";
import { ResetPasswordPage } from "./pages/public/ResetPasswordPage";
import { ActivateAccountPage } from "./pages/public/ActivateAccountPage";
import { OfferAcceptancePage } from "./pages/public/OfferAcceptancePage";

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
import { EssDashboardPage } from "./pages/company/EssDashboardPage";
import { MyRequestsPage } from "./pages/company/MyRequestsPage";
import { MyTeamPage } from "./pages/company/MyTeamPage";
import { AttendanceDashboardPage } from "./pages/company/AttendanceDashboardPage";
import { ShiftsPage } from "./pages/company/ShiftsPage";
import { HolidaysPage } from "./pages/company/HolidaysPage";
import { LeaveManagementPage } from "./pages/company/LeaveManagementPage";
import { PayrollDashboardPage } from "./pages/company/PayrollDashboardPage";
import { EmployeeCompensationPage } from "./pages/company/EmployeeCompensationPage";
import { LoansAdvancesPage } from "./pages/company/LoansAdvancesPage";
import { StatutoryConfigPage } from "./pages/company/StatutoryConfigPage";
import { StatutoryReportsPage } from "./pages/company/StatutoryReportsPage";
import { MyPayslipsPage } from "./pages/company/MyPayslipsPage";
import { JobOpeningsPage } from "./pages/company/JobOpeningsPage";
import { RecruitmentPage } from "./pages/company/RecruitmentPage";
import { PerformancePage } from "./pages/company/PerformancePage";
import { ExpensesPage } from "./pages/company/ExpensesPage";
import { HRReportsPage } from "./pages/company/HRReportsPage";
import { CompanySupportPage } from "./pages/company/CompanySupportPage";
import { AssetsPage } from "./pages/company/AssetsPage";
import { ExitOffboardingPage } from "./pages/company/ExitOffboardingPage";
import { AnnouncementsPoliciesPage } from "./pages/company/AnnouncementsPoliciesPage";
import { ShiftRosterPage } from "./pages/company/ShiftRosterPage";
import { TimesheetsPage } from "./pages/company/TimesheetsPage";
import { TrainingLmsPage } from "./pages/company/TrainingLmsPage";
import { HRLettersPage } from "./pages/company/HRLettersPage";
import { WorkflowsPage } from "./pages/company/WorkflowsPage";
import { HelpVideosPage } from "./pages/company/HelpVideosPage";

export const App: React.FC = () => (
  <ThemeProvider>
    <AuthProvider>
      <BrowserRouter basename={import.meta.env.BASE_URL.replace(/\/+$/, "") || "/"}>
      <Routes>
        {/* Public */}
        <Route path="/" element={<HomePage />} />
        <Route path="/register" element={<HomePage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
        <Route path="/activate-account" element={<ActivateAccountPage />} />
        <Route path="/offer-acceptance" element={<OfferAcceptancePage />} />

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
          <Route path="employees" element={<ProtectedRoute requiredModule="CORE_HR" requiredAnyPermission={["view_employee"]}><EmployeeDirectoryPage /></ProtectedRoute>} />
          <Route path="employees/:id" element={<ProtectedRoute requiredModule="CORE_HR" requiredAnyPermission={["view_employee"]}><EmployeeProfilePage /></ProtectedRoute>} />
          <Route path="organization" element={<ProtectedRoute requiredModule="CORE_HR" requiredAnyPermission={["manage_company_settings"]}><OrganizationSetupPage /></ProtectedRoute>} />
          <Route path="org-chart" element={<ProtectedRoute requiredModule="CORE_HR" requiredAnyPermission={["view_employee"]}><OrgChartPage /></ProtectedRoute>} />
          <Route path="attendance" element={<ProtectedRoute requiredModule="ATTENDANCE" requiredAnyPermission={["manage_attendance", "approve_leave"]}><AttendanceDashboardPage mode="admin" /></ProtectedRoute>} />
          <Route path="my-attendance" element={<ProtectedRoute requiredModule="ATTENDANCE"><AttendanceDashboardPage mode="ess" /></ProtectedRoute>} />
          <Route path="timesheets" element={<ProtectedRoute requiredModule="ATTENDANCE" requiredAnyPermission={["manage_attendance", "approve_leave"]}><TimesheetsPage mode="admin" /></ProtectedRoute>} />
          <Route path="my-timesheets" element={<ProtectedRoute requiredModule="ATTENDANCE"><TimesheetsPage mode="ess" /></ProtectedRoute>} />
          <Route path="shifts" element={<ProtectedRoute requiredModule="ATTENDANCE" requiredAnyPermission={["manage_attendance"]}><ShiftsPage /></ProtectedRoute>} />
          <Route path="holidays" element={<ProtectedRoute requiredModule="ATTENDANCE"><HolidaysPage /></ProtectedRoute>} />
          <Route path="shifts-holidays" element={<Navigate to="/company/shifts" replace />} />
          <Route path="shift-roster" element={<ProtectedRoute requiredModule="ATTENDANCE" requiredAnyPermission={["manage_attendance"]}><ShiftRosterPage /></ProtectedRoute>} />
          <Route path="leaves" element={<ProtectedRoute requiredModule="LEAVE" requiredAnyPermission={["manage_leave", "approve_leave"]}><LeaveManagementPage mode="admin" /></ProtectedRoute>} />
          <Route path="my-leaves" element={<ProtectedRoute requiredModule="LEAVE"><LeaveManagementPage mode="ess" /></ProtectedRoute>} />
          <Route path="payroll" element={<ProtectedRoute requiredModule="PAYROLL" requiredAnyPermission={["view_payroll", "process_payroll", "approve_payroll"]}><PayrollDashboardPage /></ProtectedRoute>} />
          <Route path="payroll/compensation" element={<ProtectedRoute requiredModule="PAYROLL" requiredAnyPermission={["view_payroll", "process_payroll"]}><EmployeeCompensationPage /></ProtectedRoute>} />
          <Route path="payroll/loans" element={<ProtectedRoute requiredModule="PAYROLL" requiredAnyPermission={["view_payroll", "process_payroll", "approve_payroll"]}><LoansAdvancesPage mode="admin" /></ProtectedRoute>} />
          <Route path="my-loans" element={<ProtectedRoute requiredModule="PAYROLL"><LoansAdvancesPage mode="ess" /></ProtectedRoute>} />
          <Route path="payroll/statutory" element={<ProtectedRoute requiredModule="PAYROLL" requiredAnyPermission={["view_payroll", "process_payroll"]}><StatutoryConfigPage /></ProtectedRoute>} />
          <Route path="payroll/reports" element={<ProtectedRoute requiredModule="PAYROLL" requiredAnyPermission={["view_payroll"]}><StatutoryReportsPage /></ProtectedRoute>} />
          <Route path="recruitment" element={<Navigate to="/company/recruitment/jobs" replace />} />
          <Route path="recruitment/jobs" element={<ProtectedRoute requiredModule="RECRUITMENT" requiredAnyPermission={["manage_recruitment"]}><JobOpeningsPage /></ProtectedRoute>} />
          <Route path="recruitment/tracking" element={<ProtectedRoute requiredModule="RECRUITMENT" requiredAnyPermission={["manage_recruitment"]}><RecruitmentPage /></ProtectedRoute>} />
          <Route path="performance" element={<ProtectedRoute requiredModule="PERFORMANCE" requiredAnyPermission={["manage_performance"]}><PerformancePage mode="admin" /></ProtectedRoute>} />
          <Route path="my-performance" element={<ProtectedRoute requiredModule="PERFORMANCE"><PerformancePage mode="ess" /></ProtectedRoute>} />
          <Route path="expenses" element={<ProtectedRoute requiredModule="EXPENSES" requiredAnyPermission={["approve_payroll", "view_payroll"]}><ExpensesPage mode="admin" /></ProtectedRoute>} />
          <Route path="my-expenses" element={<ProtectedRoute requiredModule="EXPENSES"><ExpensesPage mode="ess" /></ProtectedRoute>} />
          <Route path="assets" element={<ProtectedRoute requiredModule="ASSETS" requiredAnyPermission={["edit_employee", "delete_employee", "view_employee"]}><AssetsPage mode="admin" /></ProtectedRoute>} />
          <Route path="my-assets" element={<ProtectedRoute requiredModule="ASSETS"><AssetsPage mode="ess" /></ProtectedRoute>} />
          <Route path="offboarding" element={<ProtectedRoute requiredModule="OFFBOARDING" requiredAnyPermission={["edit_employee", "approve_payroll"]}><ExitOffboardingPage mode="admin" /></ProtectedRoute>} />
          <Route path="my-exit" element={<ProtectedRoute requiredModule="OFFBOARDING"><ExitOffboardingPage mode="ess" /></ProtectedRoute>} />
          <Route path="training" element={<ProtectedRoute requiredModule="LEARNING" requiredAnyPermission={["manage_company_settings", "edit_employee"]}><TrainingLmsPage mode="admin" /></ProtectedRoute>} />
          <Route path="my-training" element={<ProtectedRoute requiredModule="LEARNING"><TrainingLmsPage mode="ess" /></ProtectedRoute>} />
          <Route path="announcements" element={<ProtectedRoute requiredModule="CORE_HR" requiredAnyPermission={["manage_company_settings"]}><AnnouncementsPoliciesPage mode="admin" /></ProtectedRoute>} />
          <Route path="noticeboard" element={<ProtectedRoute requiredModule="CORE_HR"><AnnouncementsPoliciesPage mode="ess" /></ProtectedRoute>} />
          <Route path="hr-letters" element={<ProtectedRoute requiredModule="CORE_HR" requiredAnyPermission={["edit_employee"]}><HRLettersPage mode="admin" /></ProtectedRoute>} />
          <Route path="my-letters" element={<ProtectedRoute requiredModule="CORE_HR"><HRLettersPage mode="ess" /></ProtectedRoute>} />
          <Route path="workflows" element={<ProtectedRoute requiredModule="CORE_HR" requiredAnyPermission={["manage_company_settings", "approve_leave", "approve_payroll", "manage_attendance"]}><WorkflowsPage /></ProtectedRoute>} />
          <Route path="reports" element={<ProtectedRoute requiredModule="REPORTS" requiredAnyPermission={["view_employee", "manage_users", "manage_company_settings", "view_payroll", "manage_attendance", "manage_leave", "approve_leave", "manage_recruitment", "manage_performance"]}><HRReportsPage /></ProtectedRoute>} />
          <Route path="support" element={<ProtectedRoute requiredAnyPermission={["manage_company_settings", "manage_users"]}><CompanySupportPage /></ProtectedRoute>} />
          <Route path="my-payslips" element={<ProtectedRoute requiredModule="PAYROLL"><MyPayslipsPage /></ProtectedRoute>} />
          <Route path="my-dashboard" element={<EssDashboardPage />} />
          <Route path="my-requests" element={<MyRequestsPage />} />
          <Route path="my-team" element={<ProtectedRoute requiredModule="CORE_HR" requiredAnyPermission={["approve_leave", "manage_attendance"]}><MyTeamPage /></ProtectedRoute>} />
          <Route path="my-profile" element={<ProtectedRoute requiredModule="CORE_HR"><EssPortalPage /></ProtectedRoute>} />
          <Route path="profile" element={<ProtectedRoute requiredAnyPermission={["manage_company_settings"]}><CompanyProfilePage /></ProtectedRoute>} />
          <Route path="users" element={<ProtectedRoute requiredAnyPermission={["manage_users"]}><CompanyUsersPage /></ProtectedRoute>} />
          <Route path="roles" element={<ProtectedRoute requiredAnyPermission={["manage_users"]}><CompanyRolesPage /></ProtectedRoute>} />
          <Route path="subscription" element={<ProtectedRoute requiredAnyPermission={["manage_company_settings"]}><CompanySubscriptionPage /></ProtectedRoute>} />
          <Route path="settings" element={<AccountSettingsPage />} />
          <Route path="help" element={<HelpVideosPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
    </AuthProvider>
  </ThemeProvider>
);

export default App;
