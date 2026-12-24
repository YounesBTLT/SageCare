import { Button } from "@/components/common/Primitives";
import { EmptyState } from "@/components/common/EmptyState";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { SolutionSearchHero } from "@/components/technician-solutions/SolutionSearchHero";
import { SolutionsGrid } from "@/components/technician-solutions/SolutionsGrid";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { useSageArticles } from "@/hooks/useSageArticles";
import { userMessage } from "@/services/api-client";

export function TechnicianSolutionsPage() {
  const [url, setUrl] = useSearchParams();
  const [input, setInput] = useState(url.get("search") || "");
  const search = url.get("search") ?? "";
  const currentPage = Number(url.get("page"));
  const page =
      Number.isSafeInteger(currentPage) && currentPage > 0 ? currentPage : 1,
    product = url.get("produit") || "",
    typeDocument = url.get("type_document") || "";
  useEffect(() => setInput(search), [search]);
  useEffect(() => {
    if (input.trim() === search) return;
    const timer = window.setTimeout(() => {
      const next = new URLSearchParams(url);
      if (input.trim()) next.set("search", input.trim());
      else next.delete("search");
      next.set("page", "1");
      if (next.toString() !== url.toString()) setUrl(next, { replace: true });
    }, 400);
    return () => window.clearTimeout(timer);
  }, [input, url, search, setUrl]);
  const { data, loading, error, reload } = useSageArticles({
    page,
    page_size: 12,
    produit: product || undefined,
    type_document: typeDocument || undefined,
    search: url.get("search") || undefined,
  });
  const update = (key: string, value: string) => {
    const next = new URLSearchParams(url);
    if (value) next.set(key, value);
    else next.delete(key);
    next.set("page", "1");
    setUrl(next);
  };
  const setPage = (value: number) => {
    const next = new URLSearchParams(url);
    next.set("page", String(value));
    setUrl(next);
    document.getElementById("main-content")?.scrollTo?.({
      top: 0,
      behavior: window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
        ? "instant"
        : "smooth",
    });
  };
  const reset = () => {
    setInput("");
    setUrl({ page: "1" });
  };
  return (
    <div className="p-6 space-y-5">
      <SolutionSearchHero
        search={input}
        product={product}
        typeDocument={typeDocument}
        onSearchChange={setInput}
        onProductChange={(value) => update("produit", value)}
        onTypeDocumentChange={(value) => update("type_document", value)}
      />
      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState
          message={userMessage(error)}
          onRetry={() => void reload()}
        />
      ) : data && data.items.length ? (
        <>
          <div className="flex items-center justify-between">
            <h2
              aria-live="polite"
              className="text-sm font-semibold text-slate-800"
            >
              {data.total} article{data.total > 1 ? "s" : ""} trouvé
              {data.total > 1 ? "s" : ""}
            </h2>
          </div>
          <SolutionsGrid articles={data.items} />
          <nav
            aria-label="Pagination"
            className="flex items-center justify-center gap-3"
          >
            <button
              disabled={page <= 1}
              onClick={() => setPage(page - 1)}
              className="px-3 py-2 text-xs rounded-xl border bg-white disabled:opacity-40"
            >
              Précédente
            </button>
            <span className="text-xs text-slate-600">
              Page {page} sur {data.total_pages}
            </span>
            <button
              disabled={page >= data.total_pages}
              onClick={() => setPage(page + 1)}
              className="px-3 py-2 text-xs rounded-xl border bg-white disabled:opacity-40"
            >
              Suivante
            </button>
          </nav>
        </>
      ) : (
        <EmptyState
          message="Aucun article ne correspond à votre recherche."
          action={<Button onClick={reset}>Réinitialiser les filtres</Button>}
        />
      )}
    </div>
  );
}
