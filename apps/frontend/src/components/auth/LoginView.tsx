import { useState } from "react";
import { AlertCircle, ArrowRight, Eye, EyeOff, RefreshCw } from "lucide-react";
import { Link } from "react-router";
import { userMessage } from "@/services/api-client";

import { Brand, ThemeButton } from "@/components/common/Design";
export const LoginView = ({
  onLogin,
}: {
  onLogin: (
    email: string,
    password: string,
    remember: boolean,
  ) => Promise<void>;
}) => {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPass, setShowPass] = useState(false);
  const [remember, setRemember] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await onLogin(email.trim(), password, remember);
    } catch (requestError) {
      setError(userMessage(requestError, true));
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="sc-login">
      <section className="sc-login-left">
        <header>
          <Brand />
          <ThemeButton />
        </header>
        <div className="sc-login-form">
          <h1>Connectez-vous</h1>
          <p className="text-slate-500 mb-7">
            Accédez à votre espace de support ERP.
          </p>
          {error && (
            <div
              role="alert"
              className="flex items-center gap-2 bg-red-50 border border-red-200 text-red-700 text-sm rounded-xl px-4 py-3 mb-4"
            >
              <AlertCircle size={15} className="flex-shrink-0" />
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="login-email"
                className="block text-sm font-semibold text-[#0F1B2D] mb-1.5"
              >
                Adresse email
              </label>
              <input
                type="email"
                id="login-email"
                autoComplete="username"
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value);
                  setError("");
                }}
                placeholder="vous@entreprise.fr"
                className="w-full px-4 py-3 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[#1B4F8A]/25 focus:border-[#1B4F8A] transition-all bg-slate-50 placeholder:text-slate-400"
                required
              />
            </div>

            <div>
              <div className="flex justify-between items-center mb-1.5">
                <label
                  htmlFor="login-password"
                  className="block text-sm font-semibold text-[#0F1B2D]"
                >
                  Mot de passe
                </label>
                <Link
                  to="/forgot-password"
                  className="text-xs text-[#1B4F8A] hover:underline font-medium"
                >
                  Mot de passe oublié ?
                </Link>
              </div>
              <div className="relative">
                <input
                  type={showPass ? "text" : "password"}
                  id="login-password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => {
                    setPassword(e.target.value);
                    setError("");
                  }}
                  placeholder="••••••••"
                  className="w-full px-4 py-3 pr-12 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[#1B4F8A]/25 focus:border-[#1B4F8A] transition-all bg-slate-50 placeholder:text-slate-400"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPass(!showPass)}
                  aria-label={
                    showPass
                      ? "Masquer le mot de passe"
                      : "Afficher le mot de passe"
                  }
                  aria-pressed={showPass}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 p-1 focus-visible:ring-2 focus-visible:ring-blue-500 rounded-lg"
                >
                  {showPass ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                id="remember"
                checked={remember}
                onChange={(e) => setRemember(e.target.checked)}
                className="w-4 h-4 rounded border-slate-300 accent-[#1B4F8A]"
              />
              <label htmlFor="remember" className="text-sm text-slate-600">
                Se souvenir de moi
              </label>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-[#1B4F8A] hover:bg-[#163f70] text-white font-semibold py-3.5 rounded-xl transition-all flex items-center justify-center gap-2 text-sm disabled:opacity-70"
            >
              {loading ? (
                <>
                  <RefreshCw size={15} className="animate-spin" />
                  Connexion…
                </>
              ) : (
                <>
                  Se connecter <ArrowRight size={17} />
                </>
              )}
            </button>
          </form>

          <p className="sc-help">
            Besoin d’un accès ? Contactez votre administrateur.
          </p>
        </div>
        <footer>© 2026 SageCare</footer>
      </section>
      <section className="sc-coast">
        <div>
          <p>Support technique</p>
          <h2>
            Un cap clair pour
            <br />
            chaque demande.
          </h2>
          <span>
            Suivez vos tickets, échangez avec le support et trouvez des réponses
            grâce à l’assistant IA.
          </span>
        </div>
      </section>
    </main>
  );
};
