"use client";

import { FormEvent, useState } from "react";

type Mode = "signIn" | "createAccount";

export default function LoginPage() {
  const [mode, setMode] = useState<Mode>("signIn");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  function switchMode(nextMode: Mode) {
    setMode(nextMode);
    setErrorMessage("");
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSubmitting(true);
    setErrorMessage("");

    const endpoint = mode === "signIn" ? "/api/login" : "/api/register";

    try {
      const response = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ username, password }),
      });

      if (!response.ok) {
        const body = await response.json().catch(() => null);
        setErrorMessage(
          body?.error ?? (mode === "signIn" ? "Sign-in failed. Check your username and password." : "Could not create account."),
        );
        return;
      }

      globalThis.location.assign("/");
    } catch {
      setErrorMessage("Unable to reach the backend. Try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  const isSignIn = mode === "signIn";

  return (
    <main className="auth-page">
      <section className="auth-card">
        <p className="eyebrow">Project Management</p>
        <h1>{isSignIn ? "Sign in" : "Create account"}</h1>
        <p className="auth-copy">
          {isSignIn ? "Sign in to open your Kanban boards." : "Choose a username and password to get started."}
        </p>

        <form className="auth-form" onSubmit={handleSubmit}>
          <label htmlFor="username">Username</label>
          <input
            id="username"
            type="text"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            autoComplete="username"
            required
          />

          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete={isSignIn ? "current-password" : "new-password"}
            minLength={isSignIn ? undefined : 8}
            required
          />

          {errorMessage ? <p className="auth-error">{errorMessage}</p> : null}

          <button className="primary-action" type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Please wait..." : isSignIn ? "Sign in" : "Create account"}
          </button>
        </form>

        <button className="ghost-action" type="button" onClick={() => switchMode(isSignIn ? "createAccount" : "signIn")}>
          {isSignIn ? "Need an account? Create one" : "Already have an account? Sign in"}
        </button>
      </section>
    </main>
  );
}
