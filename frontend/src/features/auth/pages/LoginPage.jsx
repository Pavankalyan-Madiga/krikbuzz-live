import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      await login(email, password);
      navigate("/", { replace: true });
    } catch (error) {
      const message =
        error.response?.data?.detail ||
        "Login failed. Please check your credentials.";

      setError(
        typeof message === "string"
          ? message
          : "Unable to log in. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#080d20] px-4 py-10 text-white">
      <div className="pointer-events-none absolute -left-40 -top-40 h-[500px] w-[500px] rounded-full bg-[#087bff]/10 blur-[130px]" />
      <div className="pointer-events-none absolute -bottom-48 -right-32 h-[550px] w-[550px] rounded-full bg-[#ef3038]/10 blur-[150px]" />

      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_center,transparent_0%,#080d20_85%)]" />

      <section className="relative z-10 w-full max-w-[440px]">
        <Link to="/" className="mb-8 flex items-center justify-center gap-3">
          <img
            src="/K%20Orbital%20Cricket%20Logo.png"
            alt="Krikbuzz logo"
            className="h-14 w-14 rounded-xl object-contain"
          />

          <div>
            <h1 className="text-xl font-black tracking-tight">
              KRIKBUZZ
            </h1>
            <p className="text-[9px] font-semibold tracking-[0.3em] text-slate-400">
              THE CRICKET CENTRE
            </p>
          </div>
        </Link>

        <div className="rounded-3xl border border-[#263858] bg-[#111c38]/90 p-6 shadow-2xl shadow-black/30 backdrop-blur-xl sm:p-9">
          <div className="mb-8 text-center">
            <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-2xl border border-[#087bff]/30 bg-[#087bff]/10 text-[#087bff]">
              <Activity size={24} />
            </div>

            <p className="mb-2 text-xs font-bold uppercase tracking-[0.25em] text-[#087bff]">
              Welcome back
            </p>

            <h2 className="text-3xl font-bold tracking-tight">
              Sign in
            </h2>

            <p className="mt-2 text-sm text-slate-400">
              Your next cricket moment starts here.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label
                htmlFor="login-email"
                className="mb-2 block text-sm font-medium text-slate-200"
              >
                Email address
              </label>

              <div className="flex items-center rounded-xl border border-[#263858] bg-[#080d20]/70 px-4 transition focus-within:border-[#087bff] focus-within:ring-4 focus-within:ring-[#087bff]/10">
                <Mail size={18} className="shrink-0 text-slate-400" />

                <input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@example.com"
                  className="w-full bg-transparent px-3 py-3.5 text-sm text-white outline-none placeholder:text-slate-500"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="mb-2 block text-sm font-medium text-slate-200"
              >
                Password
              </label>

              <div className="flex items-center rounded-xl border border-[#263858] bg-[#080d20]/70 px-4 transition focus-within:border-[#087bff] focus-within:ring-4 focus-within:ring-[#087bff]/10">
                <LockKeyhole size={18} className="shrink-0 text-slate-400" />

                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Enter your password"
                  className="w-full bg-transparent px-3 py-3.5 text-sm text-white outline-none placeholder:text-slate-500"
                />

                <button
                  type="button"
                  onClick={() => setShowPassword((previous) => !previous)}
                  className="text-slate-400 transition hover:text-[#087bff]"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>

            {error && (
              <p
                role="alert"
                className="rounded-xl border border-[#ef3038]/30 bg-[#ef3038]/10 p-3 text-sm text-red-300"
              >
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="group flex w-full items-center justify-center gap-2 rounded-xl bg-[#087bff] py-3.5 text-sm font-bold text-white shadow-lg shadow-[#087bff]/20 transition hover:-translate-y-0.5 hover:bg-[#0065df] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {submitting ? "Signing in..." : "Sign in"}

              {!submitting && (
                <ArrowRight
                  size={18}
                  className="transition-transform group-hover:translate-x-1"
                />
              )}
            </button>
          </form>

          <div className="my-6 flex items-center gap-3">
            <div className="h-px flex-1 bg-[#263858]" />
            <span className="text-[10px] uppercase tracking-widest text-slate-500">
              New to Krikbuzz
            </span>
            <div className="h-px flex-1 bg-[#263858]" />
          </div>

          <p className="text-center text-sm text-slate-400">
            Don't have an account?{" "}
            <Link
              to="/register"
              className="font-semibold text-[#087bff] transition hover:text-[#60a5fa]"
            >
              Create account
            </Link>
          </p>
        </div>

        <p className="mt-6 text-center text-[11px] text-slate-500">
          © {new Date().getFullYear()} Krikbuzz · The Cricket Centre
        </p>
      </section>
    </main>
  );
}

export default LoginPage;
