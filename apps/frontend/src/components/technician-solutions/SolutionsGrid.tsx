import { articleType } from "@/utils/articleType";
import { Card } from "../common/Primitives";
import { Calendar, ChevronRight } from "lucide-react";
import { Link, useLocation } from "react-router";
import type { SageArticleListItem } from "@/types/sageArticle";
export function SolutionsGrid({
  articles,
  detailBasePath,
}: {
  articles: SageArticleListItem[];
  detailBasePath?: string;
}) {
  const location = useLocation();
  const base =
    detailBasePath ??
    (location.pathname.startsWith("/admin")
      ? "/admin/knowledge"
      : "/technician/knowledge");
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
      {articles.map((article) => (
        <Card key={article.article_uid} className="ds-article">
          <div className="mb-3">
            <div className="flex items-center gap-2 flex-wrap mb-2">
              <span className="ds-tag">
                {article.produit || "Produit non renseigné"}
              </span>
              <span className="text-xs text-slate-500">
                {articleType(article.type_document)}
              </span>
            </div>
            <h3 className="text-sm font-semibold text-slate-800 leading-tight  line-clamp-3">
              {article.probleme}
            </h3>
          </div>
          <footer>
            <time dateTime={article.updated_at}>
              <Calendar size={15} />
              {new Date(article.updated_at).toLocaleDateString("fr-FR")}
            </time>
            <Link
              state={{ listSearch: location.search }}
              aria-label={`Lire — ${article.probleme}`}
              to={`${base}/${encodeURIComponent(article.article_uid)}`}
              className="text-xs text-[#1B4F8A] font-semibold flex items-center gap-1"
            >
              Lire <ChevronRight size={15} />
            </Link>
          </footer>
        </Card>
      ))}
    </div>
  );
}
