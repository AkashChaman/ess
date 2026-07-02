export type Role = "EMPLOYEE" | "MANAGER" | "HR_ADMIN";

export type EmployeeStatus = "ACTIVE" | "DEACTIVATED";

export interface Employee {
  id: string;
  employee_code: string;
  name: string;
  email: string;
  role: Role;
  department_id: string | null;
  manager_id: string | null;
  designation: string | null;
  joining_date: string | null;
  status: EmployeeStatus;
  must_change_password: boolean;
  phone: string | null;
  address: string | null;
  emergency_contact_name: string | null;
  emergency_contact_phone: string | null;
  photo_url: string | null;
  bank_account_no: string | null;
  bank_ifsc: string | null;
  created_at: string;
  updated_at: string;
}

export interface BriefRef {
  id: string;
  name: string;
}

// GET/PATCH /employees/me — nests department/manager as {id, name} so the
// profile page doesn't need a second round trip to show their names.
export interface EmployeeProfile {
  id: string;
  employee_code: string;
  name: string;
  email: string;
  role: Role;
  department: BriefRef | null;
  manager: BriefRef | null;
  designation: string | null;
  joining_date: string | null;
  status: EmployeeStatus;
  must_change_password: boolean;
  phone: string | null;
  address: string | null;
  emergency_contact_name: string | null;
  emergency_contact_phone: string | null;
  photo_url: string | null;
  bank_account_no: string | null;
  bank_ifsc: string | null;
}

export interface ProfileUpdateRequest {
  phone?: string | null;
  address?: string | null;
  emergency_contact_name?: string | null;
  emergency_contact_phone?: string | null;
}

export interface PhotoUploadResponse {
  photo_url: string;
}

export interface EmployeeListItem {
  id: string;
  name: string;
  email: string;
  department: string | null;
  designation: string | null;
  status: EmployeeStatus;
}

export interface EmployeeListResponse {
  items: EmployeeListItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface EmployeeCreateRequest {
  employee_code: string;
  name: string;
  email: string;
  role: Role;
  department_id?: string | null;
  manager_id?: string | null;
  designation?: string | null;
  joining_date?: string | null;
  temporary_password: string;
}

export interface EmployeeAdminUpdateRequest {
  name?: string;
  email?: string;
  role?: Role;
  department_id?: string | null;
  manager_id?: string | null;
  designation?: string | null;
  joining_date?: string | null;
  phone?: string | null;
  address?: string | null;
  emergency_contact_name?: string | null;
  emergency_contact_phone?: string | null;
  bank_account_no?: string | null;
  bank_ifsc?: string | null;
}

export type LeaveRequestStatus = "PENDING" | "APPROVED" | "REJECTED";

export interface LeaveType {
  id: string;
  name: string;
  annual_quota: number;
  carry_forward_allowed: boolean;
}

export interface LeaveBalance {
  leave_type: LeaveType;
  year: number;
  allocated: number;
  used: number;
  remaining: number;
}

export interface LeaveRequest {
  id: string;
  employee: BriefRef;
  leave_type: LeaveType;
  start_date: string;
  end_date: string;
  days_count: number;
  status: LeaveRequestStatus;
  reason: string;
  approver: BriefRef | null;
  decided_at: string | null;
  created_at: string;
}

export interface LeaveRequestListResponse {
  items: LeaveRequest[];
  total: number;
  page: number;
  page_size: number;
}

export interface LeaveRequestCreateRequest {
  leave_type_id: string;
  start_date: string;
  end_date: string;
  reason: string;
}

export interface LeaveDecisionRequest {
  decision: "APPROVED" | "REJECTED";
  comment?: string;
}

export interface CalendarEntry {
  employee: BriefRef;
  start_date: string;
  end_date: string;
  leave_type: string;
  reason?: string;
}

export interface Holiday {
  id: string;
  date: string;
  name: string;
}

export interface LeaveTypeUpdateRequest {
  annual_quota?: number;
  carry_forward_allowed?: boolean;
}

export interface LeaveTypeCreateRequest {
  name: string;
  annual_quota: number;
  carry_forward_allowed?: boolean;
}

export type AttendanceStatus = "PRESENT" | "ABSENT" | "LATE" | "HALF_DAY";

export interface AttendanceRecord {
  id: string;
  date: string;
  check_in: string | null;
  check_out: string | null;
  status: AttendanceStatus;
  source: string;
}

export interface MonthlySummary {
  present: number;
  absent: number;
  late: number;
  half_day: number;
}

export interface AttendanceMeResponse {
  days: AttendanceRecord[];
  summary: MonthlySummary;
}

export type RegularizationStatus = "PENDING" | "APPROVED" | "REJECTED";

export interface RegularizationRequest {
  id: string;
  attendance: AttendanceRecord;
  employee: BriefRef;
  reason: string;
  status: RegularizationStatus;
  approver: BriefRef | null;
  decided_at: string | null;
  created_at: string;
}

export interface RegularizationCreateRequest {
  attendance_id: string;
  reason: string;
}

export interface RegularizationDecisionRequest {
  decision: "APPROVED" | "REJECTED";
  comment?: string;
}

export interface ExceptionRecord {
  attendance: AttendanceRecord;
  employee: BriefRef;
  regularization: RegularizationRequest | null;
}

export interface ShiftConfig {
  shift_start: string;
  late_threshold_minutes: number;
  half_day_threshold_hours: number;
}

export interface ShiftConfigUpdateRequest {
  shift_start?: string;
  late_threshold_minutes?: number;
  half_day_threshold_hours?: number;
}

export interface PayslipListItem {
  id: string;
  pay_period: string;
  gross: number;
  deductions: number;
  net_pay: number;
  published_at: string | null;
}

export interface BulkUploadRow {
  employee_id: string;
  gross: number;
  deductions: number;
  net_pay: number;
}

export interface BulkUploadRequest {
  pay_period: string;
  rows: BulkUploadRow[];
}

export interface BulkUploadResponse {
  pay_period: string;
  created_count: number;
  payslip_ids: string[];
}

export interface DownloadResponse {
  url: string;
  expires_at: string;
}

// Dashboard & Audit Log
export interface DashboardKPIs {
  total_headcount: number;
  active_count: number;
  deactivated_count: number;
  pending_leave_approvals: number;
  pending_regularizations: number;
  today_attendance_percentage: number;
}

export interface AuditLogItem {
  id: string;
  actor_id: string;
  action: string;
  entity: string;
  entity_id: string;
  timestamp: string;
  metadata: Record<string, unknown> | null;
}

export interface AuditLogPage {
  items: AuditLogItem[];
  total: number;
  page: number;
  page_size: number;
}

// Notifications
export interface NotificationItem {
  id: string;
  employee_id: string;
  type: string;
  message: string;
  read_at: string | null;
  created_at: string;
}

// Documents
export type DocumentVisibility = "PRIVATE" | "ORG_WIDE";

export interface DocumentListItem {
  id: string;
  employee_id: string | null;
  type: string;
  uploaded_by: string;
  visibility: DocumentVisibility;
  created_at: string;
}

export interface DocumentDownloadResponse {
  url: string;
  expires_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  employee: Employee;
}

export interface RefreshResponse {
  access_token: string;
  token_type: string;
}
