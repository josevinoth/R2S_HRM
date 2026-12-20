export interface UserProfile {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  phone: string;
  is_super_admin: boolean;
  status: "Pending" | "Active" | "Suspended" | "Inactive";
  email_verified: boolean;
  last_login: string | null;
  last_login_ip: string | null;
  created_at: string;
}

export interface TenantInfo {
  id: number;
  tenant_code: string;
  company_name: string;
  legal_company_name?: string;
  company_logo?: string | null;
  company_email?: string;
  company_phone?: string;
  registered_address?: string;
  country?: string;
  state?: string;
  city?: string;
  pincode?: string;
  timezone: string;
  currency: string;
  date_format?: string;
  financial_year_start?: string;
  status: "Pending" | "Active" | "Suspended" | "Inactive";
  subscription_status?: string | null;
  trial_end_date?: string | null;
  is_trial?: boolean;
  employee_limit?: number;
  employee_count?: number;
  active_subscription?: SubscriptionSummary | null;
  created_at?: string;
}

export interface SubscriptionPlan {
  id: number;
  plan_name: string;
  plan_code: string;
  monthly_price_per_employee: string;
  annual_price_per_employee: string;
  minimum_employee_count: number;
  maximum_employee_count: number;
  trial_days: number;
  enabled_modules: string[];
  storage_limit: number;
  support_level: string;
  is_active: boolean;
}

export interface SubscriptionSummary {
  id: number;
  tenant?: number;
  tenant_code?: string;
  company_name?: string;
  plan_id?: number;
  plan_name: string;
  plan_code: string;
  billing_cycle: "Monthly" | "Annual";
  subscription_status: "Trial" | "Active" | "Expired" | "Suspended" | "Cancelled";
  payment_status: string;
  billing_employee_count: number;
  monthly_amount: string;
  annual_amount: string;
  start_date?: string;
  end_date: string;
  enabled_modules: string[];
}

export interface AuditLogEntry {
  id: number;
  user_email: string;
  tenant_code: string;
  action: string;
  module: string;
  timestamp: string;
  ip_address: string | null;
  record_reference: string;
  success: boolean;
  details: Record<string, unknown>;
}
