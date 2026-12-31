export interface AssessmentComponent {
  id: number;
  examination_id: number;
  course_id: number;
  code: string;
  name: string;
  component_type: string;
  maximum_marks: string | number;
  passing_marks: string | number;
  weightage: string | number;
}

export interface FacultyAssignment {
  assignment_id: number;
  faculty_id: number;
  course_id: number;
  course_code: string;
  course_name: string;
  academic_term_id: number;
}

export interface AssessmentStudent {
  student_id: number;
  full_name: string;
  registration_number: string;
  roll_number: string;
}

export type MarkStatus = "PRESENT" | "ABSENT" | "PENDING";

export interface StudentMark {
  id: number;
  component_id: number;
  student_id: number;
  marks_obtained: string | number | null;
  status: MarkStatus;
  entered_by: number;
  remarks: string | null;
}

export interface MarkFormRow {
  student_id: number;
  full_name: string;
  roll_number: string;
  marks_obtained: string;
  status: MarkStatus;
  remarks: string;
}

export interface MarksSubmission {
  id: number;
  component_id: number;
  faculty_id: number;
  status: "DRAFT" | "SUBMITTED" | "APPROVED" | "RETURNED";
  submitted_at: string | null;
  reviewed_by: number | null;
  reviewed_at: string | null;
  review_remarks: string | null;
}