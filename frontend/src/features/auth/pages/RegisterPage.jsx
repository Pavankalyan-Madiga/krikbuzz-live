import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
  UserRound,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    if (password.length < 8 || password.length > 72) {
      setError("Password must contain 8 to 72 characters.");
      return;
    }

    setSubmitting(true);

    try {
      await register(fullName, email, password);

      navigate("/login", {
        replace: true,
        state: {
          message: "Account created successfully. Please log in.",
        },
      });
    } catch (error) {
      const message =
        error.response?.data?.detail ||
        "Registration failed. Please try again.";

      setError(
        typeof message === "string"
          ? message
          : "Please check your registration details."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#080d20] px-4 py-8 text-white">
      <div className="pointer-events-none absolute -left-40 -top-40 h-[500px] w-[500px] rounded-full bg-[#087bff]/10 blur-[130px]" />
      <div className="pointer-events-none absolute -bottom-48 -right-32 h-[550px] w-[550px] rounded-full bg-[#ef3038]/10 blur-[150px]" />

      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_center,transparent_0%,#080d20_85%)]" />

      <section className="relative z-10 w-full max-w-[460px]">
        <Link to="/" className="mb-7 flex items-center justify-center gap-3">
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

        <div className="rounded-3xl border border-[#263858] bg-[#111c38]/90 p-6 shadow-2xl shadow-black/30 backdrop-blur-xl sm:p-8">
          <div className="mb-6 text-center">
            <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-2xl border border-[#087bff]/30 bg-[#087bff]/10 text-[#087bff]">
              <UserRound size={22} />
            </div>

            <p className="mb-2 text-xs font-bold uppercase tracking-[0.25em] text-[#087bff]">
              Join the community
            </p>

            <h2 className="text-3xl font-bold tracking-tight">
              Create account
            </h2>

            <p className="mt-2 text-sm text-slate-400">
              Your cricket experience starts here.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="register-name"
                className="mb-2 block text-sm font-medium text-slate-200"
              >
                Full name
              </label>

              <div className="flex items-center rounded-xl border border-[#263858] bg-[#080d20]/70 px-4 transition focus-within:border-[#087bff] focus-within:ring-4 focus-within:ring-[#087bff]/10">
                <UserRound size={18} className="shrink-0 text-slate-400" />

                <input
                  id="register-name"
                  type="text"
                  autoComplete="name"
                  required
                  minLength={2}
                  maxLength={100}
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  placeholder="Your full name"
                  className="w-full bg-transparent px-3 py-3 text-sm text-white outline-none placeholder:text-slate-500"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="register-email"
                className="mb-2 block text-sm font-medium text-slate-200"
              >
                Email address
              </label>

              <div className="flex items-center rounded-xl border border-[#263858] bg-[#080d20]/70 px-4 transition focus-within:border-[#087bff] focus-within:ring-4 focus-within:ring-[#087bff]/10">
                <Mail size={18} className="shrink-0 text-slate-400" />

                <input
                  id="register-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@example.com"
                  className="w-full bg-transparent px-3 py-3 text-sm text-white outline-none placeholder:text-slate-500"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="register-password"
                className="mb-2 block text-sm font-medium text-slate-200"
              >
                Password
              </label>

              <div className="flex items-center rounded-xl border border-[#263858] bg-[#080d20]/70 px-4 transition focus-within:border-[#087bff] focus-within:ring-4 focus-within:ring-[#087bff]/10">
                <LockKeyhole size={18} className="shrink-0 text-slate-400" />

                <input
                  id="register-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="new-password"
                  required
                  minLength={8}
                  maxLength={72}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Minimum 8 characters"
                  className="w-full bg-transparent px-3 py-3 text-sm text-white outline-none placeholder:text-slate-500"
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

            <div>
              <label
                htmlFor="register-confirm-password"
                className="mb-2 block text-sm font-medium text-slate-200"
              >
                Confirm password
              </label>

              <div className="flex items-center rounded-xl border border-[#263858] bg-[#080d20]/70 px-4 transition focus-within:border-[#087bff] focus-within:ring-4 focus-within:ring-[#087bff]/10">
                <LockKeyhole size={18} className="shrink-0 text-slate-400" />

                <input
                  id="register-confirm-password"
                  type={showConfirmPassword ? "text" : "password"}
                  autoComplete="new-password"
                  required
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  placeholder="Re-enter your password"
                  className="w-full bg-transparent px-3 py-3 text-sm text-white outline-none placeholder:text-slate-500"
                />

                <button
                  type="button"
                  onClick={() =>
                    setShowConfirmPassword((previous) => !previous)
                  }
                  className="text-slate-400 transition hover:text-[#087bff]"
                  aria-label={
                    showConfirmPassword ? "Hide password" : "Show password"
                  }
                >
                  {showConfirmPassword ? (
                    <EyeOff size={18} />
                  ) : (
                    <Eye size={18} />
                  )}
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
              {submitting ? "Creating account..." : "Create account"}

              {!submitting && (
                <ArrowRight
                  size={18}
                  className="transition-transform group-hover:translate-x-1"
                />
              )}
            </button>
          </form>

          <div className="my-5 flex items-center gap-3">
            <div className="h-px flex-1 bg-[#263858]" />
            <span className="text-[10px] uppercase tracking-widest text-slate-500">
              Already a member
            </span>
            <div className="h-px flex-1 bg-[#263858]" />
          </div>

          <p className="text-center text-sm text-slate-400">
            Already have an account?{" "}
            <Link
              to="/login"
              className="font-semibold text-[#087bff] transition hover:text-[#60a5fa]"
            >
              Sign in
            </Link>
          </p>
        </div>

        <p className="mt-5 text-center text-[11px] text-slate-500">
          © {new Date().getFullYear()} Krikbuzz · The Cricket Centre
        </p>
      </section>
    </main>
  );
}

export default RegisterPage;
