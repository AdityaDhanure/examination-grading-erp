export interface Examination {
  id: number;
  code: string;
  name: string;
  status: string;
}

export interface Programme {
  id: number;
  code: string;
  name: string;
  is_active: boolean;
}

export interface Student {
  id: number;
  full_name: string;
  registration_number: string;
  roll_number: string;
  programme_id: number;
  is_active: boolean;
}

export interface Course {
  id: number;
  code: string;
  name: string;
}

export interface Schedule {
  id: number;
  examination_id: number;
  course_id: number;
  room_id: number;
  exam_date: string;
  start_time: string;
  end_time: string;
  status: string;
}

export interface EligibilityRule {
  id: number;
  examination_id: number;
  programme_id: number;
  minimum_attendance: string | number;
  require_fee_clearance: boolean;
  require_registration: boolean;
  is_active: boolean;
}

export interface EligibilityRecord {
  id: number;
  student_id: number;
  schedule_id: number;
  rule_id: number;
  attendance_percentage: string | number | null;
  fee_cleared: boolean | null;
  registration_completed: boolean | null;
  status: string;
  reason: string | null;
  evaluated_by: number | null;
  evaluated_at: string | null;
}

export interface HallTicket {
  id: number;
  ticket_number: string;
  student_id: number;
  examination_id: number;
  issued_by: number;
  issued_at: string;
  status: string;
}

export interface HallTicketItem {
  schedule_id: number;
  course_code: string;
  course_name: string;
  exam_date: string;
  start_time: string;
  end_time: string;
  room_code: string;
  building: string;
}

export interface HallTicketDetail extends HallTicket {
  student_name: string;
  registration_number: string;
  roll_number: string;
  examination_name: string;
  items: HallTicketItem[];
}