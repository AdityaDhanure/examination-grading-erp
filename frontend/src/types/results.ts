export type DecimalValue = string | number;

export type ResultStatus =
  | "DRAFT"
  | "UNDER_REVIEW"
  | "APPROVED"
  | "RETURNED"
  | "PUBLISHED";

export interface GradeBandCreate {
  letter_grade: string;
  minimum_percentage: number;
  maximum_percentage: number;
  grade_point: number;
  is_passing: boolean;
}

export interface GradeBand {
  id: number;
  letter_grade: string;
  minimum_percentage: DecimalValue;
  maximum_percentage: DecimalValue;
  grade_point: DecimalValue;
  is_passing: boolean;
}

export interface GradingScheme {
  id: number;
  programme_id: number;
  code: string;
  name: string;
  maximum_grade_point: DecimalValue;
  is_active: boolean;
}

export interface GradingSchemeDetail extends GradingScheme {
  bands: GradeBand[];
}

export interface GradingSchemeCreate {
  programme_id: number;
  code: string;
  name: string;
  maximum_grade_point: number;
  bands: GradeBandCreate[];
}

export interface CourseResult {
  id: number;
  course_id: number;
  grade_band_id: number | null;
  course_code: string;
  course_name: string;
  percentage: DecimalValue;
  letter_grade: string;
  grade_point: DecimalValue;
  credits: DecimalValue;
  outcome: string;
}

export interface StudentResult {
  id: number;
  student_id: number;
  examination_id: number;
  grading_scheme_id: number;
  total_credits: DecimalValue;
  earned_credits: DecimalValue;
  sgpa: DecimalValue | null;
  outcome: string;
  status: ResultStatus;
  calculated_by: number;
  approved_by: number | null;
  published_by: number | null;
  approved_at: string | null;
  published_at: string | null;
  remarks: string | null;
}

export interface StudentResultDetail extends StudentResult {
  student_name: string;
  registration_number: string;
  examination_name: string;
  courses: CourseResult[];
}

export interface ResultCalculate {
  student_id: number;
  examination_id: number;
  grading_scheme_id: number;
}

export interface ProgrammeOption {
  id: number;
  code: string;
  name: string;
}

export interface ExaminationOption {
  id: number;
  code: string;
  name: string;
  status: string;
}

export interface StudentOption {
  id: number;
  full_name: string;
  registration_number: string;
  programme_id: number;
}