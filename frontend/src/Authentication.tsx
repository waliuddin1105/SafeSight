
import { useEffect, useState, type FormEvent } from "react";
import { ShieldCheck, ArrowUpRight } from "lucide-react";
import { api, setCsrf } from "./api";
import type { AuthResponse, User } from "./types";
// @ts-ignore CSS is loaded by the bundler; TypeScript may not have CSS module declarations.
import "./Authentication.css";

export function Authentication({
  onLogin,
  initialError = "",
}: {
  onLogin: (user: User) => void;
  initialError?: string;
}) {
  const [error, setError] = useState(initialError);
  const [busy, setBusy] = useState(false);

  // Apply login-page-specific styles only while this component is mounted
  useEffect(() => {
    document.body.classList.add("auth-page");

    return () => {
      document.body.classList.remove("auth-page");
    };
  }, []);

  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");

    const form = new FormData(event.currentTarget);

    try {
      const current = await api<AuthResponse>("/auth/me");
      setCsrf(current.csrf_token);

      const result = await api<AuthResponse>("/auth/login", {
        method: "POST",
        body: JSON.stringify(Object.fromEntries(form)),
      });

      setCsrf(result.csrf_token);

      if (result.user) onLogin(result.user);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="signin-page">

      {/* LEFT: Authentication */}
      <section className="signin-panel">

        <header className="signin-brand">
          <div className="brand-mark">
            <ShieldCheck size={25} strokeWidth={2} />
          </div>

          <span className="brand-name">SafeSight</span>

          <span className="brand-divider" />

          <span className="brand-unit">OPERATIONS</span>
        </header>

        <div className="signin-content">

          <div className="signin-copy">
            <p className="signin-eyebrow">
              SECURE WORKSPACE
            </p>

            <h1>
              A clearer view
              <br />
              of workplace safety.
            </h1>

            <p className="signin-description">
              Sign in to your SafeSight account to access
              your industrial safety monitoring workspace.
            </p>
          </div>

          <form
            className="signin-form"
            onSubmit={login}
            aria-busy={busy}
          >
            <label htmlFor="email">
              Email address
            </label>

            <input
              id="email"
              name="email"
              type="email"
              placeholder="name@company.com"
              autoComplete="username"
              required
            />

            <label htmlFor="password">
              Password
            </label>

            <input
              id="password"
              name="password"
              type="password"
              placeholder="Enter your password"
              autoComplete="current-password"
              required
            />

            <button
              type="submit"
              disabled={busy}
              className="signin-button"
            >
              <span>
                {busy ? "Signing in..." : "Sign in"}
              </span>

              <ArrowUpRight size={19} />
            </button>
          </form>

          {error && (
            <p role="alert" className="signin-error">
              {error}
            </p>
          )}

          <p className="signin-note">
            Access is restricted to invited team members.
          </p>

        </div>

        <footer className="signin-footer">
          <span>© {new Date().getFullYear()} SafeSight</span>
          <span>Industrial Safety Monitoring</span>
        </footer>

      </section>


      {/* RIGHT: Industrial Safety Visual */}
      <aside className="signin-visual">

        <img
          className="signin-image"
          src="https://images.unsplash.com/photo-1735494032948-14ef288fc9d3?auto=format&fit=crop&w=2000&q=85"
          alt="Industrial worker wearing protective equipment inside a factory"
        />

        <div className="visual-overlay" />

        <div className="visual-top">
          <span className="visual-indicator" />
          <span>SAFESIGHT / WORKPLACE INTELLIGENCE</span>
        </div>

        <div className="visual-content">

          <p className="visual-eyebrow">
            SAFETY, IN CLEAR VIEW
          </p>

          <h2>
            See risks sooner.
            <br />
            Protect people better.
          </h2>

          <p className="visual-description">
            AI-powered industrial monitoring designed
            to help identify workplace risks and create
            safer working environments.
          </p>

          <div className="visual-categories">
            <span>PEOPLE</span>
            <span>ENVIRONMENT</span>
            <span>OPERATIONS</span>
          </div>

        </div>

        <div className="visual-credit">
          Photo by Cemrecan Yurtman / Unsplash
        </div>

      </aside>

    </main>
  );
}
