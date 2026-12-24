import { useCallback, useEffect, useState } from "react";
import { Eye, EyeOff, KeyRound } from "lucide-react";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { aiSettingsService } from "@/services/aiSettingsService";
import { userMessage } from "@/services/api-client";
import type { AISettingsStatus, LLMProvider } from "@/types/aiSettings";

export function AdminSettingsPage() {
  const [status, setStatus] = useState<AISettingsStatus | null>(null),
    [provider, setProvider] = useState<LLMProvider>("gemini"),
    [apiKey, setApiKey] = useState(""),
    [showKey, setShowKey] = useState(false),
    [loading, setLoading] = useState(true),
    [busy, setBusy] = useState<"test" | "save" | null>(null),
    [error, setError] = useState<unknown>(null),
    [notice, setNotice] = useState<string | null>(null);
  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await aiSettingsService.get();
      setStatus(data);
      setProvider(data.provider);
    } catch (reason) {
      setError(reason);
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => {
    void load();
  }, [load]);
  const test = async () => {
    if (!apiKey.trim() || busy) return;
    setBusy("test");
    setError(null);
    setNotice(null);
    try {
      setNotice((await aiSettingsService.test(provider, apiKey)).message);
    } catch (reason) {
      setError(reason);
    } finally {
      setBusy(null);
    }
  };
  const save = async () => {
    if (!apiKey.trim() || busy) return;
    setBusy("save");
    setError(null);
    setNotice(null);
    try {
      await aiSettingsService.update(provider, apiKey);
      setApiKey("");
      setShowKey(false);
      setNotice("La configuration de l'assistant IA a été mise à jour.");
      const data = await aiSettingsService.get();
      setStatus(data);
      setProvider(data.provider);
    } catch (reason) {
      setError(reason);
    } finally {
      setBusy(null);
    }
  };
  if (loading) return <LoadingState />;
  if (!status && error)
    return (
      <ErrorState message={userMessage(error)} onRetry={() => void load()} />
    );
  return (
    <div className="p-6 max-w-3xl space-y-5">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Paramètres</h1>
        <p className="text-sm text-slate-500 mt-1">
          Configuration sécurisée des services SageCare.
        </p>
      </div>
      <section className="bg-white border border-slate-200 rounded-2xl p-6 space-y-5">
        <div className="flex items-center gap-3">
          <span className="p-2 rounded-xl bg-blue-50 text-[#1B4F8A]">
            <KeyRound size={20} />
          </span>
          <div>
            <h2 className="font-semibold text-slate-900">
              Configuration de l'assistant IA
            </h2>
            <p className="text-xs text-slate-500">
              La clé enregistrée reste chiffrée et n'est jamais affichée.
            </p>
          </div>
        </div>
        <label className="block text-sm font-medium text-slate-700">
          Fournisseur IA
          <select
            aria-label="Fournisseur IA"
            value={provider}
            onChange={(e) => setProvider(e.target.value as LLMProvider)}
            className="mt-2 w-full border rounded-xl px-3 py-2.5 bg-white"
          >
            <option value="gemini">Gemini</option>
            <option value="openai">OpenAI</option>
          </select>
        </label>
        <div>
          <div className="text-sm font-medium text-slate-700">
            Clé API actuelle
          </div>
          <div className="mt-2 rounded-xl bg-slate-50 border px-3 py-2.5 text-sm text-slate-600">
            {status?.api_key_configured
              ? status.api_key_masked || "Clé API configurée"
              : "Aucune clé configurée"}
            <span className="ml-2 text-xs text-slate-400">
              (
              {status?.source === "database"
                ? "configuration enregistrée"
                : status?.source === "environment"
                  ? "environnement"
                  : "absente"}
              )
            </span>
          </div>
        </div>
        <label className="block text-sm font-medium text-slate-700">
          Nouvelle clé API
          <div className="relative mt-2">
            <input
              aria-label="Nouvelle clé API"
              type={showKey ? "text" : "password"}
              autoComplete="new-password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              className="w-full border rounded-xl px-3 py-2.5 pr-11"
              placeholder="Saisissez une nouvelle clé"
            />
            <button
              type="button"
              aria-label={
                showKey ? "Masquer la nouvelle clé" : "Afficher la nouvelle clé"
              }
              onClick={() => setShowKey((v) => !v)}
              className="absolute right-3 top-2.5 text-slate-500"
            >
              {showKey ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
          </div>
        </label>
        {!!error && <ErrorState message={userMessage(error)} />}{" "}
        {notice && (
          <p
            role="status"
            className="rounded-xl bg-green-50 border border-green-200 text-green-700 p-3 text-sm"
          >
            {notice}
          </p>
        )}
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={() => void test()}
            disabled={!apiKey.trim() || busy !== null}
            className="border border-[#1B4F8A] text-[#1B4F8A] rounded-xl px-4 py-2.5 text-sm font-semibold disabled:opacity-50"
          >
            {busy === "test" ? "Test en cours…" : "Tester la connexion"}
          </button>
          <button
            type="button"
            onClick={() => void save()}
            disabled={!apiKey.trim() || busy !== null}
            className="bg-[#1B4F8A] text-white rounded-xl px-4 py-2.5 text-sm font-semibold disabled:opacity-50"
          >
            {busy === "save" ? "Enregistrement…" : "Enregistrer"}
          </button>
        </div>
      </section>
    </div>
  );
}
