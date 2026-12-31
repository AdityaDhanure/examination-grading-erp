export type RoleCode =
  | "ADMIN"
  | "EXAM_CELL"
  | "FACULTY"
  | "STUDENT";

export interface Role {
  id: number;
  code: RoleCode;
  name: string;
  description: string | null;
}

export interface User {
  id: number;
  full_name: string;
  email: string;
  is_active: boolean;
  role: Role;
  last_login_at: string | null;
  created_at: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export const ROLE_LABELS: Record<RoleCode, string> = {
  ADMIN: "Administrator",
  EXAM_CELL: "Examination Cell",
  FACULTY: "Faculty Member",
  STUDENT: "Student",
};