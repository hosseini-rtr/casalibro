import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import type { TokenPair } from "../types";

export function AuthCallbackPage() {
  const [params] = useSearchParams();
  const { completeGoogleCallback } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const handled = useRef(false);

  useEffect(() => {
    if (handled.current) return;
    handled.current = true;

    const oauthError = params.get("error");
    const accessToken = params.get("access_token");
    const refreshToken = params.get("refresh_token");

    if (oauthError) {
      setError(`Google sign-in failed: ${oauthError}`);
      return;
    }

    if (!accessToken || !refreshToken) {
      setError("The sign-in response did not include tokens.");
      return;
    }

    const pair: TokenPair = {
      access_token: accessToken,
      refresh_token: refreshToken,
      token_type: params.get("token_type") ?? "bearer",
      expires_in: Number(params.get("expires_in") ?? 900),
    };

    completeGoogleCallback(pair)
      .then(() => navigate("/library", { replace: true }))
      .catch(() => setError("Could not finish signing in."));
  }, [params, completeGoogleCallback, navigate]);

  return (
    <div className="page-center">
      {error ? (
        <div className="auth-card narrow">
          <h2>Sign-in problem</h2>
          <p className="muted">{error}</p>
          <Link className="button primary" to="/login">
            Back to sign in
          </Link>
        </div>
      ) : (
        <div className="stack-center">
          <div className="spinner" />
          <p className="muted">Finishing sign-in…</p>
        </div>
      )}
    </div>
  );
}
