import { useCallback, useEffect, useState } from "react";
import { ChevronLeft, ExternalLink, FileText, Lightbulb } from "lucide-react";
import { articleType } from "@/utils/articleType";
import { Link, useLocation, useParams } from "react-router";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { useAuth } from "@/features/auth/auth-context";
import { ApiError, userMessage } from "@/services/api-client";
import { sageArticleService } from "@/services/sageArticleService";
import type { SageArticleDetail } from "@/types/sageArticle";

export function splitResolutionSteps(value: string | null): string[] {
  if (!value?.trim()) return [];
  const lines = value
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);
  return lines.length > 1 ? lines : [value.trim()];
}
export function safeSource(value: string) {
  try {
    const url = new URL(value);
    return ["http:", "https:"].includes(url.protocol) ? url.toString() : null;
  } catch {
    return null;
  }
}
export function ClientArticleDetailsPage() {
  const { articleId } = useParams<{ articleId: string }>();
  const { user } = useAuth();
  const [article, setArticle] = useState<SageArticleDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);
  const load = useCallback(async () => {
    if (!articleId) return;
    setLoading(true);
    setError(null);
    try {
      setArticle(await sageArticleService.getByUid(articleId));
    } catch (reason) {
      setError(reason);
    } finally {
      setLoading(false);
    }
  }, [articleId]);
  useEffect(() => {
    void load();
  }, [load]);
  const query = useLocation().state?.listSearch;
  const back =
    user?.role === "client"
      ? "/client/chat"
      : (user?.role === "admin"
          ? "/admin/knowledge"
          : "/technician/knowledge") +
        (typeof query === "string" && query.startsWith("?") ? query : "");
  if (loading) return <LoadingState />;
  if (error) {
    const missing = error instanceof ApiError && error.status === 404;
    return (
      <div className="p-4 sm:p-6">
        <ErrorState
          message={
            missing
              ? "Cet article n’existe pas ou n’est plus disponible."
              : userMessage(error)
          }
          onRetry={missing ? undefined : () => void load()}
        />
        <Link
          to={back}
          className="block text-center mt-4 text-xs text-[#1B4F8A]"
        >
          Retour à la base de connaissances
        </Link>
      </div>
    );
  }
  if (!article) return null;
  const steps = splitResolutionSteps(article.etapes_resolution);
  const source = safeSource(article.source_url);
  return (
    <div className="p-4 sm:p-6 max-w-5xl mx-auto">
      <Link
        to={back}
        className="inline-flex items-center gap-1.5 text-xs text-slate-500 hover:text-[#1B4F8A] mb-5"
      >
        <ChevronLeft size={14} /> Retour à la base de connaissances
      </Link>
      <article className="sc-article-detail bg-white rounded-2xl border border-slate-200 overflow-hidden">
        <header className="p-5 sm:p-6">
          <div className="flex flex-wrap gap-2 mb-3">
            <span className="ds-tag">
              {article.produit || "Produit non renseigné"}
            </span>
            <span className="ds-tag">{articleType(article.type_document)}</span>
          </div>
          <h1 className="text-xl font-bold leading-snug">{article.probleme}</h1>
        </header>
        <div className="p-5 sm:p-7 space-y-7">
          <section>
            <h2 className="text-sm font-semibold text-slate-800 flex items-center gap-2 mb-2">
              <FileText size={16} className="text-blue-600" />
              Problème
            </h2>
            <p className="text-sm text-slate-600 whitespace-pre-wrap">
              {article.probleme}
            </p>
          </section>
          <section>
            <h2 className="text-sm font-semibold text-slate-800 flex items-center gap-2 mb-2">
              <Lightbulb size={16} className="text-amber-500" />
              Cause probable
            </h2>
            <p className="text-sm text-slate-600 whitespace-pre-wrap">
              {article.cause_probable?.trim() || "Aucune cause précisée."}
            </p>
          </section>
          <section className="bg-blue-50 border border-blue-100 rounded-2xl p-5">
            <h2 className="text-sm font-semibold text-blue-900 mb-2">
              Solution
            </h2>
            <p className="text-sm text-blue-800 whitespace-pre-wrap">
              {article.solution?.trim() || "Non renseigné"}
            </p>
          </section>
          <section>
            <h2 className="text-sm font-semibold text-slate-800 mb-3">
              Étapes de résolution
            </h2>
            {steps.length ? (
              <ol className="space-y-3">
                {steps.map((step, index) => (
                  <li
                    key={`${index}-${step.slice(0, 20)}`}
                    className="flex gap-3 text-sm text-slate-600"
                  >
                    <span className="w-6 h-6 rounded-full bg-[#1B4F8A] text-white text-xs flex items-center justify-center flex-shrink-0">
                      {index + 1}
                    </span>
                    <span className="whitespace-pre-wrap">{step}</span>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="text-sm text-slate-500">Aucune étape détaillée.</p>
            )}
          </section>
          {article.mots_cles?.trim() && (
            <section>
              <h2 className="text-sm font-semibold text-slate-800 mb-2">
                Mots-clés
              </h2>
              <div className="flex flex-wrap gap-2">
                {article.mots_cles
                  .split(/[,;]/)
                  .map((word) => word.trim())
                  .filter(Boolean)
                  .map((word) => (
                    <span
                      key={word}
                      className="text-xs bg-slate-100 px-2 py-1 rounded-full"
                    >
                      {word}
                    </span>
                  ))}
              </div>
            </section>
          )}
          {article.question_possible?.trim() && (
            <section>
              <h2 className="text-sm font-semibold text-slate-800 mb-2">
                Question possible
              </h2>
              <p className="text-sm text-slate-600">
                {article.question_possible}
              </p>
            </section>
          )}
          {source && (
            <a
              href={source}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 text-xs font-semibold text-[#1B4F8A] border border-blue-200 rounded-xl px-4 py-3"
            >
              Source officielle Sage <ExternalLink size={14} />
            </a>
          )}
        </div>
      </article>
    </div>
  );
}
