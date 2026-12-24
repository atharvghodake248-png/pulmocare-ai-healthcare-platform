import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ShieldCheck, Stethoscope } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export const LoginPage: React.FC = () => {
  const { login, registerPatient } = useAuth();
  const navigate = useNavigate();
  const [tab, setTab] = useState<"signin" | "register">("signin");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [regName, setRegName] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [regPhone, setRegPhone] = useState("");
  const [regCity, setRegCity] = useState("");
  const [regGender, setRegGender] = useState("prefer_not_to_say");

  const redirectByRole = (role: string) => {
    if (role === "admin") navigate("/admin");
    else if (role === "doctor") navigate("/doctor");
    else navigate("/patient");
  };

  const handleSignIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const u = await login(email.trim(), password);
      redirectByRole(u.role);
    } catch (err: any) {
      setError(err.message || "Sign in failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (regPassword.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    setSubmitting(true);
    try {
      const u = await registerPatient({
        email: regEmail.trim(),
        password: regPassword,
        full_name: regName.trim(),
        phone: regPhone.trim() || undefined,
        city: regCity.trim() || undefined,
        gender: regGender,
      });
      redirectByRole(u.role);
    } catch (err: any) {
      setError(err.message || "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F5F8FC] flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-lg max-w-md w-full overflow-hidden border border-slate-200/80">
        <div className="bg-[#102A43] text-white px-6 py-6">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-[#0D9488] flex items-center justify-center text-white shadow-sm">
              <Stethoscope className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight">PulmoCare AI</h1>
              <p className="text-xs text-slate-300">Healthcare & Chest X-Ray Intelligence Platform</p>
            </div>
          </div>
        </div>

        <div className="flex border-b border-slate-200 bg-slate-50/60">
          <button
            type="button"
            onClick={() => { setTab("signin"); setError(""); }}
            className={`flex-1 py-3.5 text-sm font-semibold transition-colors ${
              tab === "signin"
                ? "text-[#0D9488] border-b-2 border-[#0D9488] bg-white"
                : "text-[#627D98] hover:text-[#243B53]"
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => { setTab("register"); setError(""); }}
            className={`flex-1 py-3.5 text-sm font-semibold transition-colors ${
              tab === "register"
                ? "text-[#0D9488] border-b-2 border-[#0D9488] bg-white"
                : "text-[#627D98] hover:text-[#243B53]"
            }`}
          >
            Patient Register
          </button>
        </div>

        <div className="p-6">
          {error && (
            <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-[#DC2626] text-sm">
              {error}
            </div>
          )}

          {tab === "signin" ? (
            <form onSubmit={handleSignIn} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-[#243B53] mb-1" htmlFor="signin-email">
                  Email Address
                </label>
                <input
                  id="signin-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="hc-input"
                  placeholder="you@example.com"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-[#243B53] mb-1" htmlFor="signin-password">
                  Password
                </label>
                <input
                  id="signin-password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="hc-input"
                  placeholder="••••••••"
                />
              </div>
              <button type="submit" disabled={submitting} className="hc-btn-primary w-full">
                {submitting ? "Signing in..." : "Sign In"}
              </button>
              <div className="text-xs text-[#627D98] bg-[#F5F8FC] p-3 rounded-lg border border-slate-200 flex gap-2">
                <ShieldCheck className="w-4 h-4 text-[#0D9488] shrink-0 mt-0.5" />
                <span>
                  Doctor accounts are onboarded and verified by an Administrator only.
                  Public registration creates a Patient account.
                </span>
              </div>
            </form>
          ) : (
            <form onSubmit={handleRegister} className="space-y-3.5">
              <div>
                <label className="block text-sm font-medium text-[#243B53] mb-1" htmlFor="reg-name">
                  Full Name *
                </label>
                <input id="reg-name" type="text" required minLength={2} value={regName} onChange={(e) => setRegName(e.target.value)} className="hc-input" />
              </div>
              <div>
                <label className="block text-sm font-medium text-[#243B53] mb-1" htmlFor="reg-email">
                  Email Address *
                </label>
                <input id="reg-email" type="email" required value={regEmail} onChange={(e) => setRegEmail(e.target.value)} className="hc-input" />
              </div>
              <div>
                <label className="block text-sm font-medium text-[#243B53] mb-1" htmlFor="reg-password">
                  Password (min 8 chars) *
                </label>
                <input id="reg-password" type="password" required minLength={8} value={regPassword} onChange={(e) => setRegPassword(e.target.value)} className="hc-input" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-[#243B53] mb-1" htmlFor="reg-phone">Phone</label>
                  <input id="reg-phone" type="text" value={regPhone} onChange={(e) => setRegPhone(e.target.value)} className="hc-input" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-[#243B53] mb-1" htmlFor="reg-city">City</label>
                  <input id="reg-city" type="text" value={regCity} onChange={(e) => setRegCity(e.target.value)} className="hc-input" />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-[#243B53] mb-1" htmlFor="reg-gender">Gender</label>
                <select id="reg-gender" value={regGender} onChange={(e) => setRegGender(e.target.value)} className="hc-input">
                  <option value="prefer_not_to_say">Prefer not to say</option>
                  <option value="male">Male</option>
                  <option value="female">Female</option>
                  <option value="other">Other</option>
                </select>
              </div>
              <button type="submit" disabled={submitting} className="hc-btn-primary w-full">
                {submitting ? "Creating account..." : "Create Patient Account"}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};
