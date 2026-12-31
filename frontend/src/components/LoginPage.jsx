import { useState } from "react";
import { LockKeyhole, Mail, Sparkles } from "lucide-react";

import BrandIdentity from "./BrandIdentity";
import "./LoginPage.css";

function LoginPage({ onLogin, onDemo, demoOnly = false, localOnly = false, onLocal }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!email.trim() || !password.trim()) {
      setError("فضلاً أدخلي البريد الإلكتروني وكلمة المرور.");
      return;
    }

    if (loading) return;
    setError("");
    setLoading(true);
    try {
      await onLogin(email.trim(), password);
    } catch (error) {
      setError(error.message || "تعذر تسجيل الدخول.");
    } finally {
      setPassword("");
      setLoading(false);
    }
  };

  return (
    <main className="login-page" dir="rtl">
      <section className="login-page__card">
        <div className="login-page__brand">
          <BrandIdentity compact />
        </div>

        {demoOnly ? (
          <p className="login-page__notice">
            نسخة عرض عامة ببيانات متجر تجريبي. لا تحتاج إلى حساب أو رفع بياناتك.
          </p>
        ) : (
          <>
            <p className="login-page__notice">
              حساب خاص لمتجرك. سجلي الدخول بحساب أنشأه مسؤول النظام.
            </p>
            <form onSubmit={handleSubmit}>
              <label className="login-page__label" htmlFor="basira-email">
                البريد الإلكتروني
              </label>

              <div className="login-page__field login-page__field--email">
                <Mail size={20} color="var(--sp-muted)" />
                <input
                  autoComplete="email"
                  className="login-page__input"
                  id="basira-email"
                  inputMode="email"
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="name@example.com"
                  type="email"
                  value={email}
                />
              </div>

              <label className="login-page__label" htmlFor="basira-password">
                كلمة المرور
              </label>

              <div className="login-page__field">
                <LockKeyhole size={20} color="var(--sp-muted)" />
                <input
                  autoComplete="current-password"
                  className="login-page__input"
                  id="basira-password"
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="••••••••"
                  type="password"
                  value={password}
                />
              </div>

              {error && (
                <p className="login-page__error" role="alert">
                  {error}
                </p>
              )}

              <button className="login-page__submit" type="submit" disabled={loading}>
                {loading ? "جارٍ تسجيل الدخول…" : "تسجيل الدخول"}
              </button>
            </form>

            <div className="login-page__divider" aria-hidden="true">
              أو
            </div>
          </>
        )}

        {localOnly && !demoOnly && <button type="button" className="login-page__demo" onClick={onLocal}>متابعة محليًا دون حساب (للتطوير فقط)</button>}
        <button
          className="login-page__demo"
          onClick={onDemo}
          disabled={loading}
          type="button"
        >
          <Sparkles size={19} aria-hidden="true" />
          جرب بصيرة
        </button>

        {!demoOnly && (
          <p className="login-page__hint">
            استكشف متجرًا جاهزًا بدون تسجيل أو رفع ملفات
          </p>
        )}
      </section>
    </main>
  );
}

export default LoginPage;
