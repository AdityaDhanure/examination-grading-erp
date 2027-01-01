import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import {
  Plus,
  CalendarDays,
  Send,
  Pencil,
} from "lucide-react";

import api, { getErrorMessage } from "../api/client";

import DataTable from "../components/DataTable";

import {
  InputField,
  SelectField,
} from "../components/FormFields";

import {
  PageHeader,
  Panel,
  LoadingState,
  ErrorMessage,
  SuccessMessage,
  StatusBadge,
} from "../components/UI";

interface AcademicTerm {
  id: number;
  academic_year: string;
  term_number: number;
  start_date: string;
  end_date: string;
  is_active: boolean;
}

interface Course {
  id: number;
  code: string;
  name: string;
  is_active: boolean;
}

interface Room {
  id: number;
  room_code: string;
  building: string;
  capacity: number;
  is_active: boolean;
}

interface Examination {
  id: number;
  academic_term_id: number;
  code: string;
  name: string;
  exam_type: string;
  start_date: string;
  end_date: string;
  status: string;
}

interface Schedule {
  id: number;
  examination_id: number;
  course_id: number;
  room_id: number;
  exam_date: string;
  start_time: string;
  end_time: string;
  status: string;
}

const initialExam = {
  academic_term_id: "",
  code: "",
  name: "",
  exam_type: "END_SEMESTER",
  start_date: "",
  end_date: "",
};

const initialRoom = {
  room_code: "",
  building: "",
  capacity: "",
};

const initialSchedule = {
  course_id: "",
  room_id: "",
  exam_date: "",
  start_time: "09:00",
  end_time: "11:00",
};

export default function ExaminationPlanning() {
  const [exams, setExams] = useState<Examination[]>([]);
  const [terms, setTerms] = useState<AcademicTerm[]>([]);
  const [courses, setCourses] = useState<Course[]>([]);
  const [rooms, setRooms] = useState<Room[]>([]);
  const [schedules, setSchedules] = useState<Schedule[]>([]);

  const [selectedId, setSelectedId] =
    useState<number | null>(null);

  const [editingId, setEditingId] =
    useState<number | null>(null);

  const [examForm, setExamForm] = useState(initialExam);
  const [roomForm, setRoomForm] = useState(initialRoom);

  const [scheduleForm, setScheduleForm] =
    useState(initialSchedule);

  const [tab, setTab] = useState("examinations");

  const [showExamForm, setShowExamForm] = useState(false);
  const [showRoomForm, setShowRoomForm] = useState(false);
  const [showScheduleForm, setShowScheduleForm] =
    useState(false);

  const [loading, setLoading] = useState(true);
  const [scheduleLoading, setScheduleLoading] =
    useState(false);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [refreshKey, setRefreshKey] = useState(0);

  const selectedExam = exams.find(
    (exam) => exam.id === selectedId
  );

  const selectedTerm = terms.find(
    (term) => term.id === Number(examForm.academic_term_id)
  );

  const editable =
    selectedExam?.status === "DRAFT" ||
    selectedExam?.status === "SCHEDULED";

  useEffect(() => {
    let active = true;

    async function loadData() {
      setLoading(true);

      try {
        const responses = await Promise.all([
          api.get<Examination[]>("/examinations"),
          api.get<AcademicTerm[]>("/academic/terms"),
          api.get<Course[]>("/academic/courses"),
          api.get<Room[]>("/examination-rooms"),
        ]);

        if (active) {
          setExams(responses[0].data);
          setTerms(responses[1].data);
          setCourses(responses[2].data);
          setRooms(responses[3].data);
        }
      } catch (err) {
        if (active) setError(getErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadData();

    return () => {
      active = false;
    };
  }, [refreshKey]);

  useEffect(() => {
    if (selectedId === null) return;

    let active = true;

    async function loadSchedules() {
      setScheduleLoading(true);
      setSchedules([]);

      try {
        const response = await api.get<Schedule[]>(
          `/examinations/${selectedId}/schedules`
        );

        if (active) setSchedules(response.data);
      } catch (err) {
        if (active) setError(getErrorMessage(err));
      } finally {
        if (active) setScheduleLoading(false);
      }
    }

    void loadSchedules();

    return () => {
      active = false;
    };
  }, [selectedId, refreshKey]);

  async function execute(
    operation: () => Promise<void>,
    message: string
  ) {
    setBusy(true);
    setError("");
    setSuccess("");

    try {
      await operation();
      setSuccess(message);
      setRefreshKey((value) => value + 1);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function createExamination(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    await execute(async () => {
      const response = await api.post<Examination>(
        "/examinations",
        {
          ...examForm,
          academic_term_id: Number(
            examForm.academic_term_id
          ),
        }
      );

      setExamForm(initialExam);
      setShowExamForm(false);
      setSelectedId(response.data.id);
      setTab("schedules");
    }, "Examination created successfully.");
  }

  async function createRoom(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    await execute(async () => {
      await api.post("/examination-rooms", {
        ...roomForm,
        capacity: Number(roomForm.capacity),
      });

      setRoomForm(initialRoom);
      setShowRoomForm(false);
    }, "Examination room created successfully.");
  }

  async function saveSchedule(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    await execute(async () => {
      const payload = {
        room_id: Number(scheduleForm.room_id),
        exam_date: scheduleForm.exam_date,
        start_time: scheduleForm.start_time,
        end_time: scheduleForm.end_time,
      };

      if (editingId !== null) {
        await api.patch(
          `/examination-schedules/${editingId}`,
          payload
        );
      } else {
        await api.post(
          `/examinations/${selectedId}/schedules`,
          {
            ...payload,
            course_id: Number(scheduleForm.course_id),
          }
        );
      }

      setEditingId(null);
      setScheduleForm(initialSchedule);
      setShowScheduleForm(false);
    }, "Examination schedule saved successfully.");
  }

  function openSchedule(exam: Examination) {
    setSelectedId(exam.id);
    setTab("schedules");
    setShowScheduleForm(false);
    setEditingId(null);
    setScheduleForm(initialSchedule);
    setError("");
    setSuccess("");
  }

  function editSchedule(schedule: Schedule) {
    setEditingId(schedule.id);

    setScheduleForm({
      course_id: String(schedule.course_id),
      room_id: String(schedule.room_id),
      exam_date: schedule.exam_date,
      start_time: schedule.start_time.slice(0, 5),
      end_time: schedule.end_time.slice(0, 5),
    });

    setShowScheduleForm(true);
  }

  async function publishExamination() {
    if (!selectedExam) return;

    if (
      !window.confirm(
        "Publish this examination timetable? Published schedules cannot currently be edited."
      )
    ) {
      return;
    }

    await execute(async () => {
      await api.post(
        `/examinations/${selectedExam.id}/publish?require_complete=true`
      );

      setShowScheduleForm(false);
    }, "Examination timetable published successfully.");
  }

  function courseName(id: number) {
    const course = courses.find((item) => item.id === id);

    return course
      ? `${course.code} — ${course.name}`
      : String(id);
  }

  function roomName(id: number) {
    return rooms.find((item) => item.id === id)
      ?.room_code || String(id);
  }

  return (
    <>
      <PageHeader
        title="Examination Planning"
        description="Create examinations, allocate rooms and publish conflict-checked timetables."
      />

      <div className="module-tabs">
        {[
          ["examinations", "Examinations"],
          ["rooms", "Examination Rooms"],
          ["schedules", "Schedules"],
        ].map(([value, label]) => (
          <button
            key={value}
            disabled={busy}
            className={tab === value ? "active" : ""}
            onClick={() => setTab(value)}
          >
            {label}
          </button>
        ))}
      </div>

      {error && <ErrorMessage message={error} />}
      {success && <SuccessMessage message={success} />}

      {loading ? (
        <LoadingState />
      ) : (
        <>
          {tab === "examinations" && (
            <>
              <div className="module-actions">
                <button
                  className="btn btn-primary"
                  disabled={busy}
                  onClick={() =>
                    setShowExamForm(!showExamForm)
                  }
                >
                  <Plus size={17} />
                  Create Examination
                </button>
              </div>

              {showExamForm && (
                <Panel title="New Examination">
                  <form onSubmit={createExamination}>
                    <div className="form-grid">
                      <SelectField
                        label="Academic term"
                        value={examForm.academic_term_id}
                        required
                        options={terms
                          .filter((term) => term.is_active)
                          .map((term) => ({
                            value: term.id,
                            label: `${term.academic_year} — Term ${term.term_number}`,
                          }))}
                        onChange={(event) =>
                          setExamForm({
                            ...examForm,
                            academic_term_id: event.target.value,
                            start_date: "",
                            end_date: "",
                          })
                        }
                      />

                      <InputField
                        label="Examination code"
                        value={examForm.code}
                        minLength={2}
                        maxLength={30}
                        required
                        onChange={(event) =>
                          setExamForm({
                            ...examForm,
                            code: event.target.value,
                          })
                        }
                      />

                      <InputField
                        label="Examination name"
                        value={examForm.name}
                        minLength={2}
                        maxLength={150}
                        required
                        onChange={(event) =>
                          setExamForm({
                            ...examForm,
                            name: event.target.value,
                          })
                        }
                      />

                      <SelectField
                        label="Examination type"
                        value={examForm.exam_type}
                        required
                        options={[
                          {
                            value: "MID_SEMESTER",
                            label: "Mid Semester",
                          },
                          {
                            value: "END_SEMESTER",
                            label: "End Semester",
                          },
                          {
                            value: "SUPPLEMENTARY",
                            label: "Supplementary",
                          },
                        ]}
                        onChange={(event) =>
                          setExamForm({
                            ...examForm,
                            exam_type: event.target.value,
                          })
                        }
                      />

                      <InputField
                        label="Start date"
                        type="date"
                        value={examForm.start_date}
                        min={selectedTerm?.start_date}
                        max={selectedTerm?.end_date}
                        required
                        onChange={(event) =>
                          setExamForm({
                            ...examForm,
                            start_date: event.target.value,
                          })
                        }
                      />

                      <InputField
                        label="End date"
                        type="date"
                        value={examForm.end_date}
                        min={
                          examForm.start_date ||
                          selectedTerm?.start_date
                        }
                        max={selectedTerm?.end_date}
                        required
                        onChange={(event) =>
                          setExamForm({
                            ...examForm,
                            end_date: event.target.value,
                          })
                        }
                      />
                    </div>

                    <div className="form-actions">
                      <button
                        type="button"
                        className="btn btn-secondary"
                        disabled={busy}
                        onClick={() =>
                          setShowExamForm(false)
                        }
                      >
                        Cancel
                      </button>

                      <button
                        type="submit"
                        className="btn btn-primary"
                        disabled={busy}
                      >
                        Create Examination
                      </button>
                    </div>
                  </form>
                </Panel>
              )}

              <Panel title="Examination Records">
                <DataTable
                  records={exams}
                  rowKey={(exam) => exam.id}
                  columns={[
                    {
                      label: "Code",
                      render: (exam) => exam.code,
                    },
                    {
                      label: "Examination",
                      render: (exam) => exam.name,
                    },
                    {
                      label: "Type",
                      render: (exam) =>
                        exam.exam_type.replaceAll("_", " "),
                    },
                    {
                      label: "Start Date",
                      render: (exam) => exam.start_date,
                    },
                    {
                      label: "End Date",
                      render: (exam) => exam.end_date,
                    },
                    {
                      label: "Status",
                      render: (exam) => (
                        <StatusBadge status={exam.status} />
                      ),
                    },
                    {
                      label: "Action",
                      render: (exam) => (
                        <button
                          className="btn btn-secondary btn-small"
                          onClick={() => openSchedule(exam)}
                        >
                          <CalendarDays size={15} />
                          Schedules
                        </button>
                      ),
                    },
                  ]}
                />
              </Panel>
            </>
          )}

          {tab === "rooms" && (
            <>
              <div className="module-actions">
                <button
                  className="btn btn-primary"
                  disabled={busy}
                  onClick={() =>
                    setShowRoomForm(!showRoomForm)
                  }
                >
                  <Plus size={17} />
                  Add Room
                </button>
              </div>

              {showRoomForm && (
                <Panel title="New Examination Room">
                  <form onSubmit={createRoom}>
                    <div className="form-grid">
                      <InputField
                        label="Room code"
                        value={roomForm.room_code}
                        maxLength={30}
                        required
                        onChange={(event) =>
                          setRoomForm({
                            ...roomForm,
                            room_code: event.target.value,
                          })
                        }
                      />

                      <InputField
                        label="Building"
                        value={roomForm.building}
                        maxLength={100}
                        required
                        onChange={(event) =>
                          setRoomForm({
                            ...roomForm,
                            building: event.target.value,
                          })
                        }
                      />

                      <InputField
                        label="Seating capacity"
                        type="number"
                        min={1}
                        step={1}
                        value={roomForm.capacity}
                        required
                        onChange={(event) =>
                          setRoomForm({
                            ...roomForm,
                            capacity: event.target.value,
                          })
                        }
                      />
                    </div>

                    <div className="form-actions">
                      <button
                        type="button"
                        className="btn btn-secondary"
                        disabled={busy}
                        onClick={() => setShowRoomForm(false)}
                      >
                        Cancel
                      </button>

                      <button
                        type="submit"
                        className="btn btn-primary"
                        disabled={busy}
                      >
                        Add Room
                      </button>
                    </div>
                  </form>
                </Panel>
              )}

              <Panel title="Available Examination Rooms">
                <DataTable
                  records={rooms}
                  rowKey={(room) => room.id}
                  columns={[
                    {
                      label: "Room Code",
                      render: (room) => room.room_code,
                    },
                    {
                      label: "Building",
                      render: (room) => room.building,
                    },
                    {
                      label: "Capacity",
                      render: (room) => room.capacity,
                    },
                    {
                      label: "Status",
                      render: (room) => (
                        <StatusBadge
                          status={
                            room.is_active
                              ? "ACTIVE"
                              : "INACTIVE"
                          }
                        />
                      ),
                    },
                  ]}
                />
              </Panel>
            </>
          )}

          {tab === "schedules" && (
            <>
              <Panel title="Select Examination">
                <SelectField
                  label="Examination"
                  value={selectedId ?? ""}
                  disabled={busy}
                  options={exams.map((exam) => ({
                    value: exam.id,
                    label: `${exam.code} — ${exam.name}`,
                  }))}
                  onChange={(event) => {
                    const exam = exams.find(
                      (item) =>
                        item.id === Number(event.target.value)
                    );

                    if (exam) {
                      openSchedule(exam);
                    } else {
                      setSelectedId(null);
                      setSchedules([]);
                      setShowScheduleForm(false);
                    }
                  }}
                />
              </Panel>

              {selectedExam && (
                <>
                  <div className="selection-summary">
                    <div>
                      <strong>{selectedExam.name}</strong>
                      <p>
                        {selectedExam.start_date} to{" "}
                        {selectedExam.end_date}
                      </p>
                    </div>

                    <StatusBadge
                      status={selectedExam.status}
                    />
                  </div>

                  <div className="module-actions">
                    {editable && (
                      <button
                        className="btn btn-primary"
                        disabled={busy || scheduleLoading}
                        onClick={() => {
                          setEditingId(null);
                          setScheduleForm(initialSchedule);
                          setShowScheduleForm(true);
                        }}
                      >
                        <Plus size={17} />
                        Add Schedule
                      </button>
                    )}

                    {selectedExam.status === "SCHEDULED" && (
                      <button
                        className="btn btn-success"
                        disabled={
                          busy ||
                          scheduleLoading ||
                          schedules.length === 0
                        }
                        onClick={() =>
                          void publishExamination()
                        }
                      >
                        <Send size={17} />
                        Publish Examination
                      </button>
                    )}
                  </div>

                  {showScheduleForm && editable && (
                    <Panel
                      title={
                        editingId
                          ? "Edit Schedule"
                          : "Create Schedule"
                      }
                    >
                      <form onSubmit={saveSchedule}>
                        <div className="form-grid">
                          <SelectField
                            label="Course"
                            value={scheduleForm.course_id}
                            disabled={editingId !== null}
                            required
                            options={courses
                              .filter((course) => course.is_active)
                              .map((course) => ({
                                value: course.id,
                                label: `${course.code} — ${course.name}`,
                              }))}
                            onChange={(event) =>
                              setScheduleForm({
                                ...scheduleForm,
                                course_id: event.target.value,
                              })
                            }
                          />

                          <SelectField
                            label="Room"
                            value={scheduleForm.room_id}
                            required
                            options={rooms
                              .filter((room) => room.is_active)
                              .map((room) => ({
                                value: room.id,
                                label: `${room.room_code} — Capacity ${room.capacity}`,
                              }))}
                            onChange={(event) =>
                              setScheduleForm({
                                ...scheduleForm,
                                room_id: event.target.value,
                              })
                            }
                          />

                          <InputField
                            label="Examination date"
                            type="date"
                            min={selectedExam.start_date}
                            max={selectedExam.end_date}
                            value={scheduleForm.exam_date}
                            required
                            onChange={(event) =>
                              setScheduleForm({
                                ...scheduleForm,
                                exam_date: event.target.value,
                              })
                            }
                          />

                          <InputField
                            label="Start time"
                            type="time"
                            value={scheduleForm.start_time}
                            required
                            onChange={(event) =>
                              setScheduleForm({
                                ...scheduleForm,
                                start_time: event.target.value,
                              })
                            }
                          />

                          <InputField
                            label="End time"
                            type="time"
                            value={scheduleForm.end_time}
                            required
                            onChange={(event) =>
                              setScheduleForm({
                                ...scheduleForm,
                                end_time: event.target.value,
                              })
                            }
                          />
                        </div>

                        <p className="form-note">
                          Room capacity, duplicate schedules,
                          room conflicts and student timetable
                          conflicts are validated by the backend.
                        </p>

                        <div className="form-actions">
                          <button
                            type="button"
                            className="btn btn-secondary"
                            disabled={busy}
                            onClick={() =>
                              setShowScheduleForm(false)
                            }
                          >
                            Cancel
                          </button>

                          <button
                            type="submit"
                            className="btn btn-primary"
                            disabled={busy}
                          >
                            Save Schedule
                          </button>
                        </div>
                      </form>
                    </Panel>
                  )}

                  <Panel title="Examination Timetable">
                    {scheduleLoading ? (
                      <LoadingState />
                    ) : (
                      <DataTable
                        records={schedules}
                        rowKey={(record) => record.id}
                        columns={[
                          {
                            label: "Course",
                            render: (record) =>
                              courseName(record.course_id),
                          },
                          {
                            label: "Room",
                            render: (record) =>
                              roomName(record.room_id),
                          },
                          {
                            label: "Date",
                            render: (record) =>
                              record.exam_date,
                          },
                          {
                            label: "Start Time",
                            render: (record) =>
                              record.start_time.slice(0, 5),
                          },
                          {
                            label: "End Time",
                            render: (record) =>
                              record.end_time.slice(0, 5),
                          },
                          {
                            label: "Status",
                            render: (record) => (
                              <StatusBadge
                                status={record.status}
                              />
                            ),
                          },
                          {
                            label: "Action",
                            render: (record) =>
                              editable ? (
                                <button
                                  className="btn btn-secondary btn-small"
                                  disabled={busy}
                                  onClick={() =>
                                    editSchedule(record)
                                  }
                                >
                                  <Pencil size={14} />
                                  Edit
                                </button>
                              ) : (
                                "Locked"
                              ),
                          },
                        ]}
                      />
                    )}
                  </Panel>
                </>
              )}
            </>
          )}
        </>
      )}
    </>
  );
}