export type Role = "EMPLOYEE" | "MANAGER" | "HR_ADMIN";

export type EmployeeStatus = "ACTIVE" | "INACTIVE";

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

export interface TokenResponse {
  access_token: string;
  token_type: string;
  employee: Employee;
}

export interface RefreshResponse {
  access_token: string;
  token_type: string;
}
