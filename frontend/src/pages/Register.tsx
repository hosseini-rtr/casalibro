import { useState, type ChangeEvent, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ApiError } from "../api/client";
import { ErrorBanner } from "../components/Feedback";

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    username: "",
    email: "",
    password: "",
    confirm: "",
  });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const set = (key: keyof typeof form) => (event: ChangeEvent<HTMLInputElement>) =>
    setForm((prev) => ({ ...prev, [key]: event.target.value }));

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);

    if (form.password !== form.confirm) {
      setError("Passwords do not match.");
      return;
    }

    setBusy(true);
    try {
      await register({
        username: form.username.trim(),
        email: form.email.trim(),
        password: form.password,
        first_name: form.first_name.trim(),
        last_name: form.last_name.trim(),
      });
      navigate("/library", { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the account. Is the API running?");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-shell">
      <section className="auth-hero">
        <div className="auth-hero-content">
          <span className="brand-mark large">C</span>
          <h1>CasaLibro</h1>
          <p>A home for the books you love and the ones still waiting on the shelf.</p>
        </div>
      </section>

      <section className="auth-panel">
        <div className="auth-card wide">
          <header>
            <h2>Create your account</h2>
            <p>Start building your personal library.</p>
          </header>

          {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

          <form onSubmit={onSubmit} className="form">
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
                title="Letters, numbers and underscores only"
                autoComplete="username"
              />
            </label>

            <label className="field">
              <span>Email</span>
              <input type="email" value={form.email} onChange={set("email")} required autoComplete="email" />
            </label>

            <div className="form-row">
              <label className="field">
                <span>Password</span>
                <input
                  type="password"
                  value={form.password}
                  onChange={set("password")}
                  required
                  minLength={8}
                  autoComplete="new-password"
                />
              </label>
              <label className="field">
                <span>Confirm password</span>
                <input
                  type="password"
                  value={form.confirm}
                  onChange={set("confirm")}
                  required
                  minLength={8}
                  autoComplete="new-password"
                />
              </label>
            </div>

            <button className="button primary" type="submit" disabled={busy}>
              {busy ? "Creating account…" : "Create account"}
            </button>
          </form>

          <p className="auth-switch">
            Already have an account? <Link to="/login">Sign in</Link>
          </p>
        </div>
      </section>
    </div>
  );
}
