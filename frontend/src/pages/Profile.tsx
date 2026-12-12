import { useState, type ChangeEvent, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { ApiError, request } from "../api/client";
import { usersApi } from "../api/services";
import { useAuth } from "../auth/AuthContext";
import { ErrorBanner } from "../components/Feedback";

export function ProfilePage() {
  const { user, refreshUser, logout } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    first_name: user?.first_name ?? "",
    last_name: user?.last_name ?? "",
    username: user?.username ?? "",
    email: user?.email ?? "",
    phone_number: user?.phone_number ?? "",
    birthday: user?.birthday ?? "",
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  if (!user) return null;

  const set = (key: keyof typeof form) => (event: ChangeEvent<HTMLInputElement>) =>
    setForm((prev) => ({ ...prev, [key]: event.target.value }));

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setSaved(false);
    setSaving(true);
    try {
      await usersApi.updateMe({
        first_name: form.first_name.trim(),
        last_name: form.last_name.trim(),
        username: form.username.trim(),
        email: form.email.trim(),
        phone_number: form.phone_number.trim() || null,
        birthday: form.birthday || null,
      });
      await refreshUser();
      setSaved(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save your profile.");
    } finally {
      setSaving(false);
    }
  };

  const deleteAccount = async () => {
    if (!window.confirm("Delete your account and everything in it? This cannot be undone.")) return;
    if (!window.confirm("Really delete your account?")) return;
    try {
      await request<void>("/users/me", { method: "DELETE" });
      await logout();
      navigate("/login");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete the account.");
    }
  };

  return (
    <div className="page narrow-page">
      <header className="page-header">
        <div>
          <h1>Profile</h1>
          <p className="muted">How you appear across CasaLibro.</p>
        </div>
      </header>

      <section className="profile-card">
        <div className="profile-head">
          <div className="avatar large">
            {user.avatar_url ? (
              <img src={user.avatar_url} alt="" referrerPolicy="no-referrer" />
            ) : (
              `${user.first_name.charAt(0)}${user.last_name.charAt(0)}`.toUpperCase()
            )}
          </div>
          <div>
            <h2>
              {user.first_name} {user.last_name}
            </h2>
            <p className="muted">@{user.username}</p>
            <div className="chips">
              <span className={`chip ${user.auth_provider === "google" ? "google" : ""}`}>
                {user.auth_provider === "google" ? "Google account" : "Local account"}
              </span>
              {user.is_verified && <span className="chip subtle">Verified</span>}
            </div>
          </div>
        </div>

        {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
        {saved && <div className="banner success">Profile saved.</div>}

        <form className="form" onSubmit={onSubmit}>
          <div className="form-row">
            <label className="field">
              <span>First name</span>
              <input value={form.first_name} onChange={set("first_name")} required maxLength={50} />
            </label>
            <label className="field">
              <span>Last name</span>
              <input value={form.last_name} onChange={set("last_name")} required maxLength={50} />
            </label>
          </div>

          <label className="field">
            <span>Username</span>
            <input
              value={form.username}
              onChange={set("username")}
              required
              minLength={3}
              maxLength={50}
              pattern="[a-zA-Z0-9_]+"
            />
          </label>

          <label className="field">
            <span>Email</span>
            <input type="email" value={form.email} onChange={set("email")} required />
          </label>

          <div className="form-row">
            <label className="field">
              <span>Phone</span>
              <input value={form.phone_number} onChange={set("phone_number")} placeholder="+123456789" />
            </label>
            <label className="field">
              <span>Birthday</span>
              <input type="date" value={form.birthday ?? ""} onChange={set("birthday")} />
            </label>
          </div>

          <button className="button primary align-start" type="submit" disabled={saving}>
            {saving ? "Saving…" : "Save changes"}
          </button>
        </form>
      </section>

      <section className="danger-zone">
        <div>
          <h3>Delete account</h3>
          <p className="muted small">Removes your account, library and reading notes permanently.</p>
        </div>
        <button className="button danger" onClick={deleteAccount}>Delete account</button>
      </section>
    </div>
  );
}
