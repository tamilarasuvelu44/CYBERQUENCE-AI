"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "../routerCompat";
import { api, download, User } from "../api";
import { useAuth } from "../auth";
import Layout from "../components/Layout";
import { Button, Card, PageHeader, StatusBadge } from "../components/ui";
import "./Insights.css";

interface Preferences {
  retention_days: number;
  save_history: boolean;
  retention_options: number[];
}

interface HealthResponse {
  status: string;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isPreferences(value: unknown): value is Preferences {
  return isRecord(value)
    && typeof value.retention_days === "number"
    && typeof value.save_history === "boolean"
    && Array.isArray(value.retention_options)
    && value.retention_options.every((option) => typeof option === "number");
}

function isHealthResponse(value: unknown): value is HealthResponse {
  return isRecord(value) && typeof value.status === "string";
}

function messageFor(error: unknown) {
  return error instanceof Error ? error.message : "The request failed unexpectedly.";
}

function HealthRow({ label, status, error }: { label: string; status: string | null; error: string }) {
  const variant = error ? "critical" : status === "ok" || status === "ready" ? "success" : status ? "warning" : "neutral";
  const text = error ? "Unavailable" : status === "ok" ? "Operational" : status === "ready" ? "Ready" : status ?? "Checking";
  return (
    <li className="settings-health-row">
      <span>{label}</span>
      <StatusBadge variant={variant}>{text}</StatusBadge>
      {error && <span className="settings-health-error">{error}</span>}
    </li>
  );
}

export default function Settings() {
  const { user, logout, updateUser } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState(user?.full_name ?? "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteConfirmation, setDeleteConfirmation] = useState("");
  const [preferences, setPreferences] = useState<Preferences | null>(null);
  const [preferencesLoading, setPreferencesLoading] = useState(true);
  const [preferencesError, setPreferencesError] = useState("");
  const [apiHealth, setApiHealth] = useState<string | null>(null);
  const [databaseHealth, setDatabaseHealth] = useState<string | null>(null);
  const [apiError, setApiError] = useState("");
  const [databaseError, setDatabaseError] = useState("");
  const [healthLoading, setHealthLoading] = useState(true);
  const [busy, setBusy] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const healthRequest = useRef(0);

  const refreshHealth = useCallback(async () => {
    const request = ++healthRequest.current;
    const isCurrent = () => request === healthRequest.current;
    setHealthLoading(true);
    setApiHealth(null);
    setDatabaseHealth(null);
    setApiError("");
    setDatabaseError("");

    await Promise.all([
      api<unknown>("/health")
        .then((result) => {
          if (!isHealthResponse(result)) throw new Error("The API health endpoint returned an invalid response.");
          if (isCurrent()) setApiHealth(result.status);
        })
        .catch((healthFailure: unknown) => {
          if (isCurrent()) setApiError(messageFor(healthFailure));
        }),
      api<unknown>("/health/ready")
        .then((result) => {
          if (!isHealthResponse(result)) throw new Error("The readiness endpoint returned an invalid response.");
          if (isCurrent()) setDatabaseHealth(result.status);
        })
        .catch((healthFailure: unknown) => {
          if (isCurrent()) setDatabaseError(messageFor(healthFailure));
        }),
    ]);

    if (isCurrent()) setHealthLoading(false);
  }, []);

  useEffect(() => {
    let active = true;
    api<unknown>("/privacy")
      .then((result) => {
        if (!isPreferences(result)) throw new Error("The privacy endpoint returned an invalid response.");
        if (active) setPreferences(result);
      })
      .catch((loadError: unknown) => {
        if (active) setPreferencesError(messageFor(loadError));
      })
      .finally(() => {
        if (active) setPreferencesLoading(false);
      });
    void refreshHealth();
    return () => {
      active = false;
      healthRequest.current += 1;
    };
  }, [refreshHealth]);

  function clearFeedback() {
    setError("");
    setMessage("");
  }

  async function saveProfile(event: FormEvent) {
    event.preventDefault();
    clearFeedback();
    const fullName = name.trim();
    if (fullName.length < 2) {
      setError("Enter a name with at least two non-space characters.");
      return;
    }

    setBusy("profile");
    try {
      const updated = await api<User>("/account/profile", {
        method: "PUT",
        body: JSON.stringify({ full_name: fullName }),
      });
      updateUser(updated);
      setName(updated.full_name);
      setMessage("Profile updated.");
    } catch (saveError) {
      setError(messageFor(saveError));
    } finally {
      setBusy("");
    }
  }

  async function savePreferences(event: FormEvent) {
    event.preventDefault();
    if (!preferences) return;
    clearFeedback();
    setBusy("preferences");
    try {
      const updated = await api<unknown>("/privacy", {
        method: "PUT",
        body: JSON.stringify({
          retention_days: preferences.retention_days,
          save_history: preferences.save_history,
        }),
      });
      if (!isPreferences(updated)) throw new Error("The privacy endpoint returned an invalid response.");
      setPreferences(updated);
      setMessage("Privacy preferences saved.");
    } catch (saveError) {
      setError(messageFor(saveError));
    } finally {
      setBusy("");
    }
  }

  async function changePassword(event: FormEvent) {
    event.preventDefault();
    clearFeedback();
    if (newPassword.length < 10 || !/[A-Za-z]/.test(newPassword) || !/\d/.test(newPassword)) {
      setError("Use at least 10 characters, including a letter and a number.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("The new password entries do not match.");
      return;
    }

    setBusy("password");
    try {
      await api("/account/password", {
        method: "POST",
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setMessage("Password changed.");
    } catch (passwordError) {
      setError(messageFor(passwordError));
    } finally {
      setBusy("");
    }
  }

  async function exportData() {
    clearFeedback();
    setBusy("export");
    try {
      await download("/privacy/export", "cyberquence-export.json");
    } catch (downloadError) {
      setError(messageFor(downloadError));
    } finally {
      setBusy("");
    }
  }

  async function deleteAccount(event: FormEvent) {
    event.preventDefault();
    clearFeedback();
    setBusy("delete");
    try {
      await api("/privacy/delete-account", {
        method: "POST",
        body: JSON.stringify({ password: deletePassword, confirm: deleteConfirmation }),
      });
      logout();
      navigate("/");
    } catch (deleteError) {
      setError(messageFor(deleteError));
      setBusy("");
    }
  }

  return (
    <Layout dashboard>
      <PageHeader
        title="Settings"
        description="Manage your account, saved-scan privacy preferences, and service status."
        actions={
          <Button variant="secondary" onClick={() => void refreshHealth()} disabled={healthLoading}>
            {healthLoading ? "Checking services..." : "Refresh service status"}
          </Button>
        }
      />

      {error && <p className="dashboard-error" role="alert">{error}</p>}
      {message && <p className="settings-success" role="status">{message}</p>}

      <section className="settings-grid" aria-label="Account settings">
        <Card>
          <h2 className="settings-heading">Profile</h2>
          <p className="settings-description">Update the name shown in your signed-in workspace.</p>
          <form className="settings-form" onSubmit={(event) => void saveProfile(event)}>
            <label>
              <span>Email address</span>
              <input className="input" type="email" value={user?.email ?? ""} readOnly aria-readonly="true" />
            </label>
            <label>
              <span>Full name</span>
              <input
                className="input"
                value={name}
                onChange={(event) => setName(event.target.value)}
                maxLength={120}
                minLength={2}
                required
              />
            </label>
            <Button type="submit" disabled={busy !== ""}>{busy === "profile" ? "Saving profile..." : "Save profile"}</Button>
          </form>
        </Card>

        <Card>
          <h2 className="settings-heading">Change password</h2>
          <p className="settings-description">Your new password must contain at least 10 characters, a letter, and a number.</p>
          <form className="settings-form" onSubmit={(event) => void changePassword(event)}>
            <label>
              <span>Current password</span>
              <input
                className="input"
                type="password"
                autoComplete="current-password"
                value={currentPassword}
                onChange={(event) => setCurrentPassword(event.target.value)}
                maxLength={128}
                required
              />
            </label>
            <label>
              <span>New password</span>
              <input
                className="input"
                type="password"
                autoComplete="new-password"
                value={newPassword}
                onChange={(event) => setNewPassword(event.target.value)}
                minLength={10}
                maxLength={128}
                required
              />
            </label>
            <label>
              <span>Confirm new password</span>
              <input
                className="input"
                type="password"
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                minLength={10}
                maxLength={128}
                required
              />
            </label>
            <Button type="submit" variant="secondary" disabled={busy !== ""}>{busy === "password" ? "Changing password..." : "Change password"}</Button>
          </form>
        </Card>
      </section>

      <section className="settings-grid settings-grid--lower">
        <Card>
          <h2 className="settings-heading">Scan history privacy</h2>
          <p className="settings-description">Uploaded files are processed for analysis and are not stored.</p>
          {preferencesError && <p className="settings-error" role="alert">Privacy preferences could not be loaded: {preferencesError}</p>}
          {preferencesLoading ? (
            <p className="dashboard-empty" role="status">Loading privacy preferences...</p>
          ) : preferences ? (
            <form className="settings-form" onSubmit={(event) => void savePreferences(event)}>
              <label className="settings-checkbox">
                <input
                  type="checkbox"
                  checked={preferences.save_history}
                  onChange={(event) => setPreferences({ ...preferences, save_history: event.target.checked })}
                />
                <span>Save my scan results and explanations.</span>
              </label>
              <label>
                <span>Automatically delete saved scans after</span>
                <select
                  className="input"
                  value={preferences.retention_days}
                  onChange={(event) => setPreferences({ ...preferences, retention_days: Number(event.target.value) })}
                >
                  {preferences.retention_options.map((days) => <option key={days} value={days}>{days} days</option>)}
                </select>
              </label>
              <Button type="submit" variant="secondary" disabled={busy !== ""}>
                {busy === "preferences" ? "Saving preferences..." : "Save privacy preferences"}
              </Button>
            </form>
          ) : (
            <p className="dashboard-empty">Privacy preferences are unavailable.</p>
          )}
        </Card>

        <Card>
          <h2 className="settings-heading">Service status</h2>
          <p className="settings-description">Live responses from the existing API and database-readiness checks.</p>
          <ul className="settings-health-list" aria-busy={healthLoading}>
            <HealthRow label="Backend API" status={apiHealth} error={apiError} />
            <HealthRow label="Database readiness" status={databaseHealth} error={databaseError} />
          </ul>
        </Card>
      </section>

      <section className="settings-grid settings-grid--lower">
        <Card>
          <h2 className="settings-heading">Appearance and notifications</h2>
          <dl className="settings-info-list">
            <div><dt>Appearance</dt><dd>Dark interface; no alternate theme preference is available.</dd></div>
            <div><dt>Notifications</dt><dd>Notification preferences are not exposed by the existing application APIs.</dd></div>
          </dl>
        </Card>
        <Card>
          <h2 className="settings-heading">Application information</h2>
          <dl className="settings-info-list">
            <div><dt>Product</dt><dd>CYBERQUENCE AI</dd></div>
            <div><dt>Purpose</dt><dd>AI-assisted cybersecurity threat analysis.</dd></div>
            <div><dt>Account</dt><dd>{user?.email ?? "Unavailable"}</dd></div>
          </dl>
        </Card>
      </section>

      <Card className="settings-data-card">
        <h2 className="settings-heading">Export your data</h2>
        <p className="settings-description">Download the account, preferences, saved scans, and security events available to you as JSON.</p>
        <Button variant="secondary" onClick={() => void exportData()} disabled={busy !== ""}>
          {busy === "export" ? "Preparing export..." : "Download data export"}
        </Button>
      </Card>

      <Card className="settings-delete-card">
        <h2 className="settings-heading">Delete account</h2>
        <p className="settings-description">Permanently deletes your account and saved scans. This cannot be undone.</p>
        <form className="settings-form" onSubmit={(event) => void deleteAccount(event)}>
          <label>
            <span>Confirm with your password</span>
            <input
              className="input"
              type="password"
              autoComplete="current-password"
              value={deletePassword}
              onChange={(event) => setDeletePassword(event.target.value)}
              required
            />
          </label>
          <label>
            <span>Type DELETE to confirm</span>
            <input
              className="input"
              value={deleteConfirmation}
              onChange={(event) => setDeleteConfirmation(event.target.value)}
              required
            />
          </label>
          <Button
            type="submit"
            variant="secondary"
            disabled={busy !== "" || !deletePassword || deleteConfirmation !== "DELETE"}
            className="settings-delete-button"
          >
            {busy === "delete" ? "Deleting account..." : "Delete account permanently"}
          </Button>
        </form>
      </Card>
    </Layout>
  );
}
