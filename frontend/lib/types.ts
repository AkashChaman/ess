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

export interface TokenResponse {
  access_token: string;
  token_type: string;
  employee: Employee;
}

export interface RefreshResponse {
  access_token: string;
  token_type: string;
}
