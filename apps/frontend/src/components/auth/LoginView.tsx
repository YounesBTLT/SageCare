import { useState } from "react";
import { AlertCircle, BookOpen, Bot, Eye, RefreshCw, Ticket } from "lucide-react";
import { Link } from "react-router";
import { userMessage } from "@/services/api-client";

const SageCareIcon = ({ size = 32 }: { size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <path d="M16 2.5L27.5 9.25V22.75L16 29.5L4.5 22.75V9.25L16 2.5Z" fill="url(#sc1)" />
    <path d="M19.5 11L14 17.5H18.5L13 22" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    <defs>
      <linearGradient id="sc1" x1="4.5" y1="2.5" x2="27.5" y2="29.5" gradientUnits="userSpaceOnUse">
        <stop stopColor="#1B6FBF" />
        <stop offset="1" stopColor="#3B9EEB" />
      </linearGradient>
    </defs>
  </svg>
);
export const LoginView = ({ onLogin }: { onLogin: (email: string, password: string, remember: boolean) => Promise<void> }) => {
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
    try { await onLogin(email.trim(), password, remember); }
    catch (requestError) { setError(userMessage(requestError, true)); }
    finally { setLoading(false); }
  };

  return (
    <div className="min-h-screen flex font-[Inter,system-ui,sans-serif]">
      {/* Brand panel */}
      <div className="hidden lg:flex flex-col w-[52%] bg-[#0F2544] relative overflow-hidden">
        <div className="absolute inset-0">
          <div className="absolute inset-0 bg-gradient-to-br from-[#0F2544] via-[#1B3A6B] to-[#0B1E38]" />
          <svg className="absolute inset-0 w-full h-full opacity-[0.07]" preserveAspectRatio="none">
            {Array.from({ length: 14 }).map((_, i) => (
              <line key={`v${i}`} x1={`${i * 50}`} y1="0" x2={`${i * 50}`} y2="100%" stroke="white" strokeWidth="0.5" />
            ))}
            {Array.from({ length: 20 }).map((_, i) => (
              <line key={`h${i}`} x1="0" y1={`${i * 50}`} x2="100%" y2={`${i * 50}`} stroke="white" strokeWidth="0.5" />
            ))}
          </svg>
          <svg className="absolute top-16 right-8 opacity-20" width="220" height="220" viewBox="0 0 220 220">
            <path d="M110 15L198 62.5V157.5L110 205L22 157.5V62.5Z" stroke="#2D8EE4" strokeWidth="1.5" fill="none" />
            <path d="M110 40L178 77.5V152.5L110 190L42 152.5V77.5Z" stroke="#7C3AED" strokeWidth="1" fill="none" strokeOpacity="0.5" />
          </svg>
          <svg className="absolute bottom-24 left-8 opacity-15" width="160" height="160" viewBox="0 0 160 160">
            <path d="M80 10L144 45V115L80 150L16 115V45Z" stroke="#7C3AED" strokeWidth="1.5" fill="none" />
          </svg>
          {/* Network nodes */}
          <svg className="absolute inset-0 w-full h-full opacity-25" viewBox="0 0 680 900">
            <circle cx="160" cy="220" r="4" fill="#2D8EE4" />
            <circle cx="450" cy="370" r="3" fill="#7C3AED" />
            <circle cx="90" cy="520" r="5" fill="#2D8EE4" />
            <circle cx="520" cy="160" r="3" fill="#7C3AED" />
            <circle cx="340" cy="620" r="4" fill="#2D8EE4" />
            <circle cx="270" cy="310" r="3" fill="#7C3AED" />
            <line x1="160" y1="220" x2="450" y2="370" stroke="#2D8EE4" strokeWidth="0.5" />
            <line x1="450" y1="370" x2="90" y2="520" stroke="#7C3AED" strokeWidth="0.5" />
            <line x1="160" y1="220" x2="520" y2="160" stroke="#2D8EE4" strokeWidth="0.5" />
            <line x1="450" y1="370" x2="340" y2="620" stroke="#7C3AED" strokeWidth="0.5" />
            <line x1="270" y1="310" x2="160" y2="220" stroke="#2D8EE4" strokeWidth="0.5" />
            <line x1="270" y1="310" x2="450" y2="370" stroke="#7C3AED" strokeWidth="0.5" />
          </svg>
        </div>

        <div className="relative z-10 flex flex-col h-full p-12">
          <div className="flex items-center gap-3">
            <SageCareIcon size={42} />
            <div>
              <div className="text-white text-xl font-bold tracking-tight" style={{ fontFamily: "Manrope, sans-serif" }}>SageCare</div>
              <div className="text-blue-300 text-xs font-medium tracking-wide">Support ERP Intelligent</div>
            </div>
          </div>

          <div className="flex-1 flex flex-col justify-center max-w-md">
            <div className="inline-flex items-center gap-2 bg-white/10 rounded-full px-4 py-1.5 text-blue-200 text-xs mb-7 border border-white/20 w-fit">
              <div className="w-1.5 h-1.5 bg-green-400 rounded-full" />
              Plateforme opérationnelle · 99.9% disponibilité
            </div>
            <h1 className="text-[2.4rem] font-bold text-white leading-tight mb-4" style={{ fontFamily: "Manrope, sans-serif" }}>
              Support Sage/ERP<br />
              <span className="text-blue-300">augmenté par l'IA</span>
            </h1>
            <p className="text-blue-200 text-base leading-relaxed mb-8">
              Résolvez vos incidents plus rapidement grâce à notre assistant IA spécialisé et à notre base de connaissances Sage.
            </p>

            <div className="space-y-3.5">
              {[
                { icon: Bot, text: "Assistant IA avec sources vérifiées" },
                { icon: Ticket, text: "Tickets traités en moins de 4h en moyenne" },
                { icon: BookOpen, text: "Base de connaissances Sage/ERP complète" },
              ].map(({ icon: Icon, text }) => (
                <div key={text} className="flex items-center gap-3 text-blue-100 text-sm">
                  <div className="w-8 h-8 bg-white/10 rounded-xl flex items-center justify-center border border-white/20 flex-shrink-0">
                    <Icon size={15} className="text-blue-300" />
                  </div>
                  {text}
                </div>
              ))}
            </div>
          </div>

          <p className="text-blue-500 text-xs">© 2026 SageCare · Partenaire intégrateur Sage certifié</p>
        </div>
      </div>

      {/* Form panel */}
      <div className="flex-1 flex items-center justify-center p-8 bg-white">
        <div className="w-full max-w-[400px]">
          <div className="flex items-center gap-2 mb-8 lg:hidden">
            <SageCareIcon size={30} />
            <span className="text-[#0F2544] text-xl font-bold" style={{ fontFamily: "Manrope, sans-serif" }}>SageCare</span>
          </div>

          <h2 className="text-2xl font-bold text-[#0F1B2D] mb-1" style={{ fontFamily: "Manrope, sans-serif" }}>Connectez-vous</h2>
          <p className="text-slate-500 text-sm mb-7">Accédez à votre espace support ERP</p>

          {error && (
            <div className="flex items-center gap-2 bg-red-50 border border-red-200 text-red-700 text-sm rounded-xl px-4 py-3 mb-4">
              <AlertCircle size={15} className="flex-shrink-0" />
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="login-email" className="block text-sm font-semibold text-[#0F1B2D] mb-1.5">Adresse email</label>
              <input
                type="email"
                id="login-email"
                value={email}
                onChange={e => { setEmail(e.target.value); setError(""); }}
                placeholder="vous@entreprise.fr"
                className="w-full px-4 py-3 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[#1B4F8A]/25 focus:border-[#1B4F8A] transition-all bg-slate-50 placeholder:text-slate-400"
                required
              />
            </div>

            <div>
              <div className="flex justify-between items-center mb-1.5">
                <label htmlFor="login-password" className="block text-sm font-semibold text-[#0F1B2D]">Mot de passe</label>
                <Link to="/forgot-password" className="text-xs text-[#1B4F8A] hover:underline font-medium">Mot de passe oublié ?</Link>
              </div>
              <div className="relative">
                <input
                  type={showPass ? "text" : "password"}
                  id="login-password"
                  value={password}
                  onChange={e => { setPassword(e.target.value); setError(""); }}
                  placeholder="••••••••"
                  className="w-full px-4 py-3 pr-12 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[#1B4F8A]/25 focus:border-[#1B4F8A] transition-all bg-slate-50 placeholder:text-slate-400"
                  required
                />
                <button type="button" onClick={() => setShowPass(!showPass)} aria-label={showPass ? "Masquer le mot de passe" : "Afficher le mot de passe"} aria-pressed={showPass} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 p-1 focus-visible:ring-2 focus-visible:ring-blue-500 rounded-lg">
                  <Eye size={17} />
                </button>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <input type="checkbox" id="remember" checked={remember} onChange={e => setRemember(e.target.checked)} className="w-4 h-4 rounded border-slate-300 accent-[#1B4F8A]" />
              <label htmlFor="remember" className="text-sm text-slate-600">Se souvenir de moi</label>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-[#1B4F8A] hover:bg-[#163f70] text-white font-semibold py-3.5 rounded-xl transition-all flex items-center justify-center gap-2 text-sm disabled:opacity-70"
            >
              {loading ? <><RefreshCw size={15} className="animate-spin" />Connexion…</> : "Se connecter"}
            </button>
          </form>

          <p className="text-center text-xs text-slate-400 mt-8">
            Besoin d'un accès ? Contactez votre administrateur SageCare.
          </p>
        </div>
      </div>
    </div>
  );
};
