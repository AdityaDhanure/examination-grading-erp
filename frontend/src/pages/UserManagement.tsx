import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import { Plus, RefreshCw } from "lucide-react";

import api, { getErrorMessage } from "../api/client";

import { useAuth } from "../auth/AuthContext";

import type {
  User,
  Role,
} from "../types/auth";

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

const initialForm = {
  full_name: "",
  email: "",
  password: "",
  role_code: "",
};

export default function UserManagement() {
  const { user: currentUser } = useAuth();

  const [users, setUsers] = useState<User[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);

  const [form, setForm] = useState(initialForm);
  const [showForm, setShowForm] = useState(false);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let active = true;

    async function loadData() {
      setLoading(true);
      setError("");

      try {
        const [usersResponse, rolesResponse] =
          await Promise.all([
            api.get<User[]>("/users"),
            api.get<Role[]>("/roles"),
          ]);

        if (active) {
          setUsers(usersResponse.data);
          setRoles(rolesResponse.data);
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

  async function createUser(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      const response = await api.post<User>(
        "/users",
        {
          ...form,
          full_name: form.full_name.trim(),
          email: form.email.trim(),
        }
      );

      setUsers((previous) => [
        ...previous,
        response.data,
      ]);

      setForm(initialForm);
      setShowForm(false);
      setSuccess("User account created successfully.");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function toggleStatus(record: User) {
    const action = record.is_active
      ? "deactivate"
      : "activate";

    if (
      !window.confirm(
        `Are you sure you want to ${action} ${record.full_name}?`
      )
    ) {
      return;
    }

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      const response = await api.patch<User>(
        `/users/${record.id}/status`,
        { is_active: !record.is_active }
      );

      setUsers((previous) =>
        previous.map((item) =>
          item.id === record.id
            ? response.data
            : item
        )
      );

      setSuccess("Account status updated successfully.");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader
        title="User Management"
        description="Manage system accounts and role-based access."
        action={
          <div className="button-group">
            <button
              className="btn btn-secondary"
              disabled={loading || busy}
              onClick={() =>
                setRefreshKey((value) => value + 1)
              }
            >
              <RefreshCw size={17} />
              Refresh
            </button>

            <button
              className="btn btn-primary"
              disabled={busy}
              onClick={() => {
                setShowForm(!showForm);
                setForm(initialForm);
              }}
            >
              <Plus size={17} />
              Create User
            </button>
          </div>
        }
      />

      {error && <ErrorMessage message={error} />}
      {success && <SuccessMessage message={success} />}

      {showForm && (
        <Panel title="Create New User">
          <form onSubmit={createUser}>
            <div className="form-grid">
              <InputField
                label="Full name"
                value={form.full_name}
                maxLength={150}
                required
                onChange={(event) =>
                  setForm({
                    ...form,
                    full_name: event.target.value,
                  })
                }
              />

              <InputField
                label="Email address"
                type="email"
                value={form.email}
                maxLength={255}
                required
                onChange={(event) =>
                  setForm({
                    ...form,
                    email: event.target.value,
                  })
                }
              />

              <InputField
                label="Temporary password"
                type="password"
                autoComplete="new-password"
                value={form.password}
                minLength={12}
                maxLength={128}
                required
                onChange={(event) =>
                  setForm({
                    ...form,
                    password: event.target.value,
                  })
                }
              />

              <SelectField
                label="Role"
                value={form.role_code}
                required
                options={roles.map((role) => ({
                  value: role.code,
                  label: role.name,
                }))}
                onChange={(event) =>
                  setForm({
                    ...form,
                    role_code: event.target.value,
                  })
                }
              />
            </div>

            <p className="form-note">
              Faculty and student accounts require a
              corresponding academic profile to use
              their academic services.
            </p>

            <div className="form-actions">
              <button
                type="button"
                className="btn btn-secondary"
                disabled={busy}
                onClick={() => {
                  setShowForm(false);
                  setForm(initialForm);
                }}
              >
                Cancel
              </button>

              <button
                type="submit"
                className="btn btn-primary"
                disabled={busy}
              >
                {busy ? "Creating..." : "Create Account"}
              </button>
            </div>
          </form>
        </Panel>
      )}

      <Panel title="System Users">
        {loading ? (
          <LoadingState />
        ) : (
          <DataTable
            records={users}
            rowKey={(record) => record.id}
            columns={[
              {
                label: "ID",
                render: (record) => record.id,
              },
              {
                label: "Full Name",
                render: (record) => record.full_name,
              },
              {
                label: "Email",
                render: (record) => record.email,
              },
              {
                label: "Role",
                render: (record) => record.role.name,
              },
              {
                label: "Status",
                render: (record) => (
                  <StatusBadge
                    status={
                      record.is_active
                        ? "ACTIVE"
                        : "INACTIVE"
                    }
                  />
                ),
              },
              {
                label: "Action",
                render: (record) => (
                  <button
                    className={`btn btn-small ${
                      record.is_active
                        ? "btn-danger"
                        : "btn-secondary"
                    }`}
                    disabled={
                      busy ||
                      record.id === currentUser?.id
                    }
                    onClick={() =>
                      void toggleStatus(record)
                    }
                  >
                    {record.is_active
                      ? "Deactivate"
                      : "Activate"}
                  </button>
                ),
              },
            ]}
          />
        )}
      </Panel>
    </>
  );
}