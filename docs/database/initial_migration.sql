BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 9b079386c1ac

CREATE TABLE academic_terms (
    id SERIAL NOT NULL, 
    academic_year VARCHAR(9) NOT NULL, 
    term_number INTEGER NOT NULL, 
    start_date DATE NOT NULL, 
    end_date DATE NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_academic_terms PRIMARY KEY (id), 
    CONSTRAINT ck_academic_terms_valid_date_range CHECK (end_date >= start_date), 
    CONSTRAINT ck_academic_terms_valid_term_number CHECK (term_number IN (1, 2)), 
    CONSTRAINT uq_academic_term_year_number UNIQUE (academic_year, term_number)
);

CREATE TABLE departments (
    id SERIAL NOT NULL, 
    code VARCHAR(20) NOT NULL, 
    name VARCHAR(150) NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_departments PRIMARY KEY (id), 
    CONSTRAINT uq_departments_code UNIQUE (code), 
    CONSTRAINT uq_departments_name UNIQUE (name)
);

CREATE TABLE examination_rooms (
    id SERIAL NOT NULL, 
    room_code VARCHAR(30) NOT NULL, 
    building VARCHAR(100) NOT NULL, 
    capacity INTEGER NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_examination_rooms PRIMARY KEY (id), 
    CONSTRAINT ck_examination_rooms_positive_capacity CHECK (capacity > 0), 
    CONSTRAINT uq_examination_rooms_room_code UNIQUE (room_code)
);

CREATE TABLE roles (
    id SERIAL NOT NULL, 
    code VARCHAR(50) NOT NULL, 
    name VARCHAR(100) NOT NULL, 
    description TEXT, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_roles PRIMARY KEY (id), 
    CONSTRAINT uq_roles_code UNIQUE (code), 
    CONSTRAINT uq_roles_name UNIQUE (name)
);

CREATE TABLE programmes (
    id SERIAL NOT NULL, 
    department_id INTEGER NOT NULL, 
    code VARCHAR(30) NOT NULL, 
    name VARCHAR(150) NOT NULL, 
    duration_semesters INTEGER NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_programmes PRIMARY KEY (id), 
    CONSTRAINT ck_programmes_positive_duration CHECK (duration_semesters > 0), 
    CONSTRAINT fk_programmes_department_id_departments FOREIGN KEY(department_id) REFERENCES departments (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_programmes_code UNIQUE (code)
);

CREATE INDEX ix_programmes_department_id ON programmes (department_id);

CREATE TABLE users (
    id SERIAL NOT NULL, 
    role_id INTEGER NOT NULL, 
    full_name VARCHAR(150) NOT NULL, 
    email VARCHAR(255) NOT NULL, 
    password_hash VARCHAR(255) NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    last_login_at TIMESTAMP WITH TIME ZONE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_users PRIMARY KEY (id), 
    CONSTRAINT fk_users_role_id_roles FOREIGN KEY(role_id) REFERENCES roles (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_users_email UNIQUE (email)
);

CREATE INDEX ix_users_role_id ON users (role_id);

CREATE TABLE audit_logs (
    id SERIAL NOT NULL, 
    user_id INTEGER, 
    action VARCHAR(100) NOT NULL, 
    entity_type VARCHAR(100), 
    entity_id INTEGER, 
    details JSONB, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_audit_logs PRIMARY KEY (id), 
    CONSTRAINT fk_audit_logs_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_audit_logs_action ON audit_logs (action);

CREATE INDEX ix_audit_logs_user_id ON audit_logs (user_id);

CREATE TABLE courses (
    id SERIAL NOT NULL, 
    programme_id INTEGER NOT NULL, 
    code VARCHAR(30) NOT NULL, 
    name VARCHAR(150) NOT NULL, 
    credits NUMERIC(5, 2) NOT NULL, 
    semester_number INTEGER NOT NULL, 
    course_type VARCHAR(20) NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_courses PRIMARY KEY (id), 
    CONSTRAINT ck_courses_valid_course_type CHECK (course_type IN ('THEORY', 'PRACTICAL', 'PROJECT')), 
    CONSTRAINT ck_courses_positive_credits CHECK (credits > 0), 
    CONSTRAINT ck_courses_positive_semester CHECK (semester_number > 0), 
    CONSTRAINT fk_courses_programme_id_programmes FOREIGN KEY(programme_id) REFERENCES programmes (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_courses_code UNIQUE (code)
);

CREATE INDEX ix_courses_programme_id ON courses (programme_id);

CREATE TABLE examinations (
    id SERIAL NOT NULL, 
    academic_term_id INTEGER NOT NULL, 
    code VARCHAR(30) NOT NULL, 
    name VARCHAR(150) NOT NULL, 
    exam_type VARCHAR(30) NOT NULL, 
    start_date DATE NOT NULL, 
    end_date DATE NOT NULL, 
    status VARCHAR(20) DEFAULT 'DRAFT' NOT NULL, 
    created_by INTEGER NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_examinations PRIMARY KEY (id), 
    CONSTRAINT ck_examinations_valid_exam_type CHECK (exam_type IN ('MID_SEMESTER', 'END_SEMESTER', 'SUPPLEMENTARY')), 
    CONSTRAINT ck_examinations_valid_status CHECK (status IN ('DRAFT', 'SCHEDULED', 'PUBLISHED', 'COMPLETED', 'CANCELLED')), 
    CONSTRAINT ck_examinations_valid_date_range CHECK (end_date >= start_date), 
    CONSTRAINT fk_examinations_academic_term_id_academic_terms FOREIGN KEY(academic_term_id) REFERENCES academic_terms (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_examinations_created_by_users FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_examination_term_code UNIQUE (academic_term_id, code)
);

CREATE INDEX ix_examinations_academic_term_id ON examinations (academic_term_id);

CREATE TABLE faculty (
    id SERIAL NOT NULL, 
    user_id INTEGER NOT NULL, 
    department_id INTEGER NOT NULL, 
    employee_code VARCHAR(30) NOT NULL, 
    designation VARCHAR(100) NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_faculty PRIMARY KEY (id), 
    CONSTRAINT fk_faculty_department_id_departments FOREIGN KEY(department_id) REFERENCES departments (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_faculty_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_faculty_employee_code UNIQUE (employee_code), 
    CONSTRAINT uq_faculty_user_id UNIQUE (user_id)
);

CREATE INDEX ix_faculty_department_id ON faculty (department_id);

CREATE TABLE grading_schemes (
    id SERIAL NOT NULL, 
    programme_id INTEGER NOT NULL, 
    code VARCHAR(30) NOT NULL, 
    name VARCHAR(100) NOT NULL, 
    maximum_grade_point NUMERIC(5, 2) DEFAULT '10.00' NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_grading_schemes PRIMARY KEY (id), 
    CONSTRAINT ck_grading_schemes_positive_maximum_grade_point CHECK (maximum_grade_point > 0), 
    CONSTRAINT fk_grading_schemes_programme_id_programmes FOREIGN KEY(programme_id) REFERENCES programmes (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_programme_grading_scheme UNIQUE (programme_id, code)
);

CREATE INDEX ix_grading_schemes_programme_id ON grading_schemes (programme_id);

CREATE TABLE students (
    id SERIAL NOT NULL, 
    user_id INTEGER NOT NULL, 
    programme_id INTEGER NOT NULL, 
    registration_number VARCHAR(30) NOT NULL, 
    roll_number VARCHAR(30) NOT NULL, 
    admission_year INTEGER NOT NULL, 
    current_semester INTEGER NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_students PRIMARY KEY (id), 
    CONSTRAINT ck_students_positive_semester CHECK (current_semester > 0), 
    CONSTRAINT fk_students_programme_id_programmes FOREIGN KEY(programme_id) REFERENCES programmes (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_students_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_students_registration_number UNIQUE (registration_number), 
    CONSTRAINT uq_students_user_id UNIQUE (user_id)
);

CREATE INDEX ix_students_programme_id ON students (programme_id);

CREATE TABLE assessment_components (
    id SERIAL NOT NULL, 
    examination_id INTEGER NOT NULL, 
    course_id INTEGER NOT NULL, 
    code VARCHAR(30) NOT NULL, 
    name VARCHAR(100) NOT NULL, 
    component_type VARCHAR(20) NOT NULL, 
    maximum_marks NUMERIC(7, 2) NOT NULL, 
    passing_marks NUMERIC(7, 2) NOT NULL, 
    weightage NUMERIC(5, 2) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_assessment_components PRIMARY KEY (id), 
    CONSTRAINT ck_assessment_components_valid_component_type CHECK (component_type IN ('INTERNAL', 'EXTERNAL', 'PRACTICAL', 'PROJECT', 'VIVA')), 
    CONSTRAINT ck_assessment_components_positive_maximum_marks CHECK (maximum_marks > 0), 
    CONSTRAINT ck_assessment_components_valid_passing_marks CHECK (passing_marks >= 0 AND passing_marks <= maximum_marks), 
    CONSTRAINT ck_assessment_components_valid_weightage CHECK (weightage > 0 AND weightage <= 100), 
    CONSTRAINT fk_assessment_components_course_id_courses FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_assessment_components_examination_id_examinations FOREIGN KEY(examination_id) REFERENCES examinations (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_exam_course_component UNIQUE (examination_id, course_id, code)
);

CREATE INDEX ix_assessment_components_course_id ON assessment_components (course_id);

CREATE INDEX ix_assessment_components_examination_id ON assessment_components (examination_id);

CREATE TABLE course_enrollments (
    id SERIAL NOT NULL, 
    student_id INTEGER NOT NULL, 
    course_id INTEGER NOT NULL, 
    academic_term_id INTEGER NOT NULL, 
    status VARCHAR(20) DEFAULT 'ENROLLED' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_course_enrollments PRIMARY KEY (id), 
    CONSTRAINT ck_course_enrollments_valid_enrollment_status CHECK (status IN ('ENROLLED', 'COMPLETED', 'WITHDRAWN')), 
    CONSTRAINT fk_course_enrollments_academic_term_id_academic_terms FOREIGN KEY(academic_term_id) REFERENCES academic_terms (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_course_enrollments_course_id_courses FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_course_enrollments_student_id_students FOREIGN KEY(student_id) REFERENCES students (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_student_course_term UNIQUE (student_id, course_id, academic_term_id)
);

CREATE INDEX ix_course_enrollments_academic_term_id ON course_enrollments (academic_term_id);

CREATE INDEX ix_course_enrollments_course_id ON course_enrollments (course_id);

CREATE INDEX ix_course_enrollments_student_id ON course_enrollments (student_id);

CREATE TABLE eligibility_rules (
    id SERIAL NOT NULL, 
    examination_id INTEGER NOT NULL, 
    programme_id INTEGER NOT NULL, 
    minimum_attendance NUMERIC(5, 2) NOT NULL, 
    require_fee_clearance BOOLEAN DEFAULT false NOT NULL, 
    require_registration BOOLEAN DEFAULT true NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_eligibility_rules PRIMARY KEY (id), 
    CONSTRAINT ck_eligibility_rules_valid_attendance_threshold CHECK (minimum_attendance BETWEEN 0 AND 100), 
    CONSTRAINT fk_eligibility_rules_examination_id_examinations FOREIGN KEY(examination_id) REFERENCES examinations (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_eligibility_rules_programme_id_programmes FOREIGN KEY(programme_id) REFERENCES programmes (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_eligibility_exam_programme UNIQUE (examination_id, programme_id)
);

CREATE INDEX ix_eligibility_rules_examination_id ON eligibility_rules (examination_id);

CREATE INDEX ix_eligibility_rules_programme_id ON eligibility_rules (programme_id);

CREATE TABLE examination_schedules (
    id SERIAL NOT NULL, 
    examination_id INTEGER NOT NULL, 
    course_id INTEGER NOT NULL, 
    room_id INTEGER NOT NULL, 
    exam_date DATE NOT NULL, 
    start_time TIME WITHOUT TIME ZONE NOT NULL, 
    end_time TIME WITHOUT TIME ZONE NOT NULL, 
    status VARCHAR(20) DEFAULT 'SCHEDULED' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_examination_schedules PRIMARY KEY (id), 
    CONSTRAINT ck_examination_schedules_valid_status CHECK (status IN ('SCHEDULED', 'COMPLETED', 'CANCELLED')), 
    CONSTRAINT ck_examination_schedules_valid_time_range CHECK (end_time > start_time), 
    CONSTRAINT fk_examination_schedules_course_id_courses FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_examination_schedules_examination_id_examinations FOREIGN KEY(examination_id) REFERENCES examinations (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_examination_schedules_room_id_examination_rooms FOREIGN KEY(room_id) REFERENCES examination_rooms (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_examination_course_schedule UNIQUE (examination_id, course_id)
);

CREATE INDEX ix_examination_schedules_course_id ON examination_schedules (course_id);

CREATE INDEX ix_examination_schedules_examination_id ON examination_schedules (examination_id);

CREATE INDEX ix_examination_schedules_room_id ON examination_schedules (room_id);

CREATE TABLE faculty_assignments (
    id SERIAL NOT NULL, 
    faculty_id INTEGER NOT NULL, 
    course_id INTEGER NOT NULL, 
    academic_term_id INTEGER NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_faculty_assignments PRIMARY KEY (id), 
    CONSTRAINT fk_faculty_assignments_academic_term_id_academic_terms FOREIGN KEY(academic_term_id) REFERENCES academic_terms (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_faculty_assignments_course_id_courses FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_faculty_assignments_faculty_id_faculty FOREIGN KEY(faculty_id) REFERENCES faculty (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_faculty_course_term UNIQUE (faculty_id, course_id, academic_term_id)
);

CREATE INDEX ix_faculty_assignments_academic_term_id ON faculty_assignments (academic_term_id);

CREATE INDEX ix_faculty_assignments_course_id ON faculty_assignments (course_id);

CREATE INDEX ix_faculty_assignments_faculty_id ON faculty_assignments (faculty_id);

CREATE TABLE grade_bands (
    id SERIAL NOT NULL, 
    grading_scheme_id INTEGER NOT NULL, 
    letter_grade VARCHAR(5) NOT NULL, 
    minimum_percentage NUMERIC(5, 2) NOT NULL, 
    maximum_percentage NUMERIC(5, 2) NOT NULL, 
    grade_point NUMERIC(5, 2) NOT NULL, 
    is_passing BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_grade_bands PRIMARY KEY (id), 
    CONSTRAINT ck_grade_bands_nonnegative_grade_point CHECK (grade_point >= 0), 
    CONSTRAINT ck_grade_bands_valid_percentage_range CHECK (minimum_percentage >= 0 AND maximum_percentage <= 100 AND minimum_percentage < maximum_percentage), 
    CONSTRAINT fk_grade_bands_grading_scheme_id_grading_schemes FOREIGN KEY(grading_scheme_id) REFERENCES grading_schemes (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_scheme_letter_grade UNIQUE (grading_scheme_id, letter_grade)
);

CREATE INDEX ix_grade_bands_grading_scheme_id ON grade_bands (grading_scheme_id);

CREATE TABLE hall_tickets (
    id SERIAL NOT NULL, 
    ticket_number VARCHAR(50) NOT NULL, 
    student_id INTEGER NOT NULL, 
    examination_id INTEGER NOT NULL, 
    issued_by INTEGER NOT NULL, 
    issued_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    status VARCHAR(20) DEFAULT 'ISSUED' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_hall_tickets PRIMARY KEY (id), 
    CONSTRAINT ck_hall_tickets_valid_status CHECK (status IN ('ISSUED', 'REVOKED')), 
    CONSTRAINT fk_hall_tickets_examination_id_examinations FOREIGN KEY(examination_id) REFERENCES examinations (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_hall_tickets_issued_by_users FOREIGN KEY(issued_by) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_hall_tickets_student_id_students FOREIGN KEY(student_id) REFERENCES students (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_student_examination_ticket UNIQUE (student_id, examination_id), 
    CONSTRAINT uq_hall_tickets_ticket_number UNIQUE (ticket_number)
);

CREATE INDEX ix_hall_tickets_examination_id ON hall_tickets (examination_id);

CREATE INDEX ix_hall_tickets_student_id ON hall_tickets (student_id);

CREATE TABLE student_results (
    id SERIAL NOT NULL, 
    student_id INTEGER NOT NULL, 
    examination_id INTEGER NOT NULL, 
    grading_scheme_id INTEGER NOT NULL, 
    total_credits NUMERIC(7, 2) DEFAULT '0' NOT NULL, 
    earned_credits NUMERIC(7, 2) DEFAULT '0' NOT NULL, 
    sgpa NUMERIC(5, 2), 
    outcome VARCHAR(20) DEFAULT 'PENDING' NOT NULL, 
    status VARCHAR(20) DEFAULT 'DRAFT' NOT NULL, 
    calculated_by INTEGER NOT NULL, 
    approved_by INTEGER, 
    approved_at TIMESTAMP WITH TIME ZONE, 
    published_by INTEGER, 
    published_at TIMESTAMP WITH TIME ZONE, 
    remarks TEXT, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_student_results PRIMARY KEY (id), 
    CONSTRAINT ck_student_results_valid_outcome CHECK (outcome IN ('PENDING', 'PASS', 'FAIL')), 
    CONSTRAINT ck_student_results_valid_status CHECK (status IN ('DRAFT', 'UNDER_REVIEW', 'APPROVED', 'RETURNED', 'PUBLISHED')), 
    CONSTRAINT ck_student_results_nonnegative_sgpa CHECK (sgpa >= 0), 
    CONSTRAINT ck_student_results_valid_credits CHECK (total_credits >= 0 AND earned_credits >= 0 AND earned_credits <= total_credits), 
    CONSTRAINT fk_student_results_approved_by_users FOREIGN KEY(approved_by) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_student_results_calculated_by_users FOREIGN KEY(calculated_by) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_student_results_examination_id_examinations FOREIGN KEY(examination_id) REFERENCES examinations (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_student_results_grading_scheme_id_grading_schemes FOREIGN KEY(grading_scheme_id) REFERENCES grading_schemes (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_student_results_published_by_users FOREIGN KEY(published_by) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_student_results_student_id_students FOREIGN KEY(student_id) REFERENCES students (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_student_examination_result UNIQUE (student_id, examination_id)
);

CREATE INDEX ix_student_results_examination_id ON student_results (examination_id);

CREATE INDEX ix_student_results_student_id ON student_results (student_id);

CREATE TABLE course_results (
    id SERIAL NOT NULL, 
    student_result_id INTEGER NOT NULL, 
    course_id INTEGER NOT NULL, 
    grade_band_id INTEGER, 
    percentage NUMERIC(5, 2) NOT NULL, 
    letter_grade VARCHAR(5) NOT NULL, 
    grade_point NUMERIC(5, 2) NOT NULL, 
    credits NUMERIC(5, 2) NOT NULL, 
    outcome VARCHAR(20) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_course_results PRIMARY KEY (id), 
    CONSTRAINT ck_course_results_valid_outcome CHECK (outcome IN ('PASS', 'FAIL', 'ABSENT')), 
    CONSTRAINT ck_course_results_positive_credits CHECK (credits > 0), 
    CONSTRAINT ck_course_results_nonnegative_grade_point CHECK (grade_point >= 0), 
    CONSTRAINT ck_course_results_valid_percentage CHECK (percentage BETWEEN 0 AND 100), 
    CONSTRAINT fk_course_results_course_id_courses FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_course_results_grade_band_id_grade_bands FOREIGN KEY(grade_band_id) REFERENCES grade_bands (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_course_results_student_result_id_student_results FOREIGN KEY(student_result_id) REFERENCES student_results (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_result_course UNIQUE (student_result_id, course_id)
);

CREATE INDEX ix_course_results_course_id ON course_results (course_id);

CREATE INDEX ix_course_results_student_result_id ON course_results (student_result_id);

CREATE TABLE marks_submissions (
    id SERIAL NOT NULL, 
    component_id INTEGER NOT NULL, 
    faculty_id INTEGER NOT NULL, 
    status VARCHAR(20) DEFAULT 'DRAFT' NOT NULL, 
    submitted_at TIMESTAMP WITH TIME ZONE, 
    reviewed_by INTEGER, 
    reviewed_at TIMESTAMP WITH TIME ZONE, 
    review_remarks TEXT, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_marks_submissions PRIMARY KEY (id), 
    CONSTRAINT ck_marks_submissions_valid_status CHECK (status IN ('DRAFT', 'SUBMITTED', 'APPROVED', 'RETURNED')), 
    CONSTRAINT fk_marks_submissions_component_id_assessment_components FOREIGN KEY(component_id) REFERENCES assessment_components (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_marks_submissions_faculty_id_faculty FOREIGN KEY(faculty_id) REFERENCES faculty (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_marks_submissions_reviewed_by_users FOREIGN KEY(reviewed_by) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_component_submission UNIQUE (component_id)
);

CREATE INDEX ix_marks_submissions_faculty_id ON marks_submissions (faculty_id);

CREATE TABLE student_eligibility (
    id SERIAL NOT NULL, 
    student_id INTEGER NOT NULL, 
    schedule_id INTEGER NOT NULL, 
    rule_id INTEGER NOT NULL, 
    attendance_percentage NUMERIC(5, 2), 
    fee_cleared BOOLEAN, 
    registration_completed BOOLEAN, 
    status VARCHAR(20) DEFAULT 'PENDING' NOT NULL, 
    reason TEXT, 
    evaluated_by INTEGER, 
    evaluated_at TIMESTAMP WITH TIME ZONE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_student_eligibility PRIMARY KEY (id), 
    CONSTRAINT ck_student_eligibility_valid_status CHECK (status IN ('PENDING', 'ELIGIBLE', 'INELIGIBLE')), 
    CONSTRAINT ck_student_eligibility_valid_attendance_percentage CHECK (attendance_percentage BETWEEN 0 AND 100), 
    CONSTRAINT fk_student_eligibility_evaluated_by_users FOREIGN KEY(evaluated_by) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_student_eligibility_rule_id_eligibility_rules FOREIGN KEY(rule_id) REFERENCES eligibility_rules (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_student_eligibility_schedule_id_examination_schedules FOREIGN KEY(schedule_id) REFERENCES examination_schedules (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_student_eligibility_student_id_students FOREIGN KEY(student_id) REFERENCES students (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_student_schedule_eligibility UNIQUE (student_id, schedule_id)
);

CREATE INDEX ix_student_eligibility_schedule_id ON student_eligibility (schedule_id);

CREATE INDEX ix_student_eligibility_student_id ON student_eligibility (student_id);

CREATE TABLE student_marks (
    id SERIAL NOT NULL, 
    component_id INTEGER NOT NULL, 
    student_id INTEGER NOT NULL, 
    marks_obtained NUMERIC(7, 2), 
    status VARCHAR(20) DEFAULT 'PENDING' NOT NULL, 
    entered_by INTEGER NOT NULL, 
    remarks TEXT, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_student_marks PRIMARY KEY (id), 
    CONSTRAINT ck_student_marks_valid_mark_status CHECK ((status = 'PRESENT' AND marks_obtained IS NOT NULL AND marks_obtained >= 0) OR (status IN ('PENDING', 'ABSENT') AND marks_obtained IS NULL)), 
    CONSTRAINT ck_student_marks_valid_status CHECK (status IN ('PENDING', 'PRESENT', 'ABSENT')), 
    CONSTRAINT fk_student_marks_component_id_assessment_components FOREIGN KEY(component_id) REFERENCES assessment_components (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_student_marks_entered_by_users FOREIGN KEY(entered_by) REFERENCES users (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_student_marks_student_id_students FOREIGN KEY(student_id) REFERENCES students (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_student_component_mark UNIQUE (component_id, student_id)
);

CREATE INDEX ix_student_marks_component_id ON student_marks (component_id);

CREATE INDEX ix_student_marks_student_id ON student_marks (student_id);

CREATE TABLE hall_ticket_items (
    id SERIAL NOT NULL, 
    hall_ticket_id INTEGER NOT NULL, 
    schedule_id INTEGER NOT NULL, 
    eligibility_id INTEGER NOT NULL, 
    CONSTRAINT pk_hall_ticket_items PRIMARY KEY (id), 
    CONSTRAINT fk_hall_ticket_items_eligibility_id_student_eligibility FOREIGN KEY(eligibility_id) REFERENCES student_eligibility (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_hall_ticket_items_hall_ticket_id_hall_tickets FOREIGN KEY(hall_ticket_id) REFERENCES hall_tickets (id) ON DELETE CASCADE, 
    CONSTRAINT fk_hall_ticket_items_schedule_id_examination_schedules FOREIGN KEY(schedule_id) REFERENCES examination_schedules (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_ticket_schedule UNIQUE (hall_ticket_id, schedule_id)
);

CREATE INDEX ix_hall_ticket_items_hall_ticket_id ON hall_ticket_items (hall_ticket_id);

CREATE INDEX ix_hall_ticket_items_schedule_id ON hall_ticket_items (schedule_id);

INSERT INTO alembic_version (version_num) VALUES ('9b079386c1ac') RETURNING alembic_version.version_num;

COMMIT;

