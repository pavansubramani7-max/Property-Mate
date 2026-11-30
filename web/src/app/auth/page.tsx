"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, KeyRound, Lock, ShieldCheck, UserPlus } from "lucide-react";
import { loginAccount, recoverPassword, registerAccount } from "@/lib/api";

export default function AuthPage() {
  const router = useRouter();
  const [tab, setTab] = useState<"login" | "register" | "recover">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [organisation, setOrganisation] = useState("Personal");
  const [role, setRole] = useState("customer");
  const [privacyAck, setPrivacyAck] = useState(true);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const [okMsg, setOkMsg] = useState("");

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    setOkMsg("");
    if (!privacyAck) {
      setErr("Confirm isolated session privacy handling to sign in.");
      return;
    }
    setLoading(true);
    try {
      await loginAccount(username.trim(), password);
      router.push("/workspace");
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "Authentication declined.");
    } finally {
      setLoading(false);
    }
  }

  async function handleRegister(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    setOkMsg("");
    setLoading(true);
    try {
      await registerAccount({ username, full_name: fullName, password, role, organisation });
      setOkMsg(`Account '${username}' created. Switch to Sign In to enter LEGIT AI.`);
      setTab("login");
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "Registration failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleRecover(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    setOkMsg("");
    setLoading(true);
    try {
      const res = await recoverPassword({ username, full_name: fullName, new_password: password });
      setOkMsg(res.message);
      setTab("login");
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "Recovery verification failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-navy-950 text-slate-900 dark:text-slate-100 flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md space-y-4">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-xs font-bold text-amber-700 dark:text-amber-300 hover:underline"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to LEGIT AI Home
        </Link>

        <div className="rounded-2xl border border-slate-200 dark:border-amber-500/30 bg-white dark:bg-navy-900 p-6 shadow-2xl space-y-5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500/15 border border-amber-500/40 text-amber-600 dark:text-amber-300 font-bold">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-slate-900 dark:text-white">
                LEGIT AI Gateway
              </h1>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Argon2id · 5-Attempt Lockout · Tenant-Isolated Storage
              </p>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-1 rounded-xl bg-slate-100 dark:bg-navy-950 p-1 text-xs font-bold">
            <button
              onClick={() => setTab("login")}
              className={`rounded-lg py-2 ${
                tab === "login" ? "bg-amber-600 text-white" : "text-slate-600 dark:text-slate-300"
              }`}
            >
              Sign In
            </button>
            <button
              onClick={() => setTab("register")}
              className={`rounded-lg py-2 ${
                tab === "register" ? "bg-amber-600 text-white" : "text-slate-600 dark:text-slate-300"
              }`}
            >
              Create Account
            </button>
            <button
              onClick={() => setTab("recover")}
              className={`rounded-lg py-2 ${
                tab === "recover" ? "bg-amber-600 text-white" : "text-slate-600 dark:text-slate-300"
              }`}
            >
              Recover
            </button>
          </div>

          {err && (
            <div className="rounded-xl border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-600 dark:text-red-300">
              {err}
            </div>
          )}
          {okMsg && (
            <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-700 dark:text-emerald-300">
              {okMsg}
            </div>
          )}

          {tab === "login" && (
            <form onSubmit={handleLogin} className="space-y-3.5 text-sm">
              <div>
                <label className="block text-xs font-semibold mb-1">Username</label>
                <input
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  required
                  placeholder="demo_user"
                  className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-navy-950 px-3.5 py-2.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Password</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  placeholder="Enter password"
                  className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-navy-950 px-3.5 py-2.5 text-sm"
                />
              </div>
              <label className="flex items-start gap-2 text-xs text-slate-600 dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={privacyAck}
                  onChange={(e) => setPrivacyAck(e.target.checked)}
                  className="mt-0.5"
                />
                <span>Isolate uploads per account & keep external AI opt-out disabled by default</span>
              </label>
              <button
                type="submit"
                disabled={loading}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-amber-600 py-2.5 text-xs font-bold uppercase tracking-wider text-white hover:bg-amber-700"
              >
                <Lock className="h-4 w-4" /> {loading ? "Verifying..." : "Secure Access"}
              </button>

              <div className="pt-2 border-t border-slate-200 dark:border-slate-800">
                <p className="text-[11px] font-semibold text-slate-500 mb-2">
                  Local Evaluation Sandbox Quick Fill:
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {[
                    ["demo_user", "User@PropertyMate1", "Homebuyer"],
                    ["lawyer_demo", "Lawyer@PropertyMate1", "Lawyer"],
                    ["enterprise_demo", "Enterprise@PropertyMate1", "Enterprise"],
                  ].map(([u, p, lbl]) => (
                    <button
                      type="button"
                      key={u}
                      onClick={() => {
                        setUsername(u);
                        setPassword(p);
                      }}
                      className="rounded-lg border border-slate-200 dark:border-slate-700 px-2.5 py-1 text-[11px] hover:border-amber-500/50"
                    >
                      {lbl} ({u})
                    </button>
                  ))}
                </div>
              </div>
            </form>
          )}

          {tab === "register" && (
            <form onSubmit={handleRegister} className="space-y-3 text-xs">
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                placeholder="Username"
                className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-navy-950 px-3.5 py-2.5 text-sm"
              />
              <input
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
                placeholder="Full Name"
                className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-navy-950 px-3.5 py-2.5 text-sm"
              />
              <div className="grid grid-cols-2 gap-2">
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-navy-950 px-3 py-2 text-xs"
                >
                  <option value="customer">Customer</option>
                  <option value="lawyer">Lawyer</option>
                  <option value="consultant">Consultant</option>
                  <option value="builder">Builder</option>
                </select>
                <input
                  value={organisation}
                  onChange={(e) => setOrganisation(e.target.value)}
                  placeholder="Organisation"
                  className="rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-navy-950 px-3 py-2 text-xs"
                />
              </div>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                placeholder="Password (min 8 chars, upper + lower + digit)"
                className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-navy-950 px-3.5 py-2.5 text-sm"
              />
              <button
                type="submit"
                disabled={loading}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-amber-600 py-2.5 text-xs font-bold text-white"
              >
                <UserPlus className="h-4 w-4" /> Create Enterprise Account
              </button>
            </form>
          )}

          {tab === "recover" && (
            <form onSubmit={handleRecover} className="space-y-3 text-xs">
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                placeholder="Username"
                className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-navy-950 px-3.5 py-2.5 text-sm"
              />
              <input
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
                placeholder="Registered Full Name"
                className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-navy-950 px-3.5 py-2.5 text-sm"
              />
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                placeholder="New Strong Password"
                className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-navy-950 px-3.5 py-2.5 text-sm"
              />
              <button
                type="submit"
                disabled={loading}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-amber-600 py-2.5 text-xs font-bold text-white"
              >
                <KeyRound className="h-4 w-4" /> Verify & Reset Password
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
