import { Button, Input } from "../common/Primitives";
import { Search } from "lucide-react";
const products = [
  "",
  "Sage 100",
  "Sage Comptabilité",
  "Sage X3",
  "Sage Paie",
  "Sage FRP",
];
export function SolutionSearchHero({
  search,
  product,
  typeDocument,
  onSearchChange,
  onProductChange,
  onTypeDocumentChange,
}: {
  search: string;
  product: string;
  typeDocument: string;
  onSearchChange: (value: string) => void;
  onProductChange: (value: string) => void;
  onTypeDocumentChange: (value: string) => void;
}) {
  return (
    <>
      <section className="sc-knowledge bg-white border rounded-2xl p-5 sm:p-8">
        <h1 className="text-2xl font-bold mb-2">Base de connaissances Sage</h1>
        <p className="text-slate-500 text-sm mb-6">
          Documentation technique, guides de résolution et procédures Sage/ERP
        </p>
        <div className="ds-search">
          <div className="flex items-center">
            <Search size={17} className="text-slate-400" />
          </div>
          <label htmlFor="solution-search" className="sr-only">
            Rechercher dans la base de connaissances
          </label>
          <Input
            type="search"
            aria-keyshortcuts="Control+/ Meta+/"
            id="solution-search"
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Rechercher dans la base de connaissances…"
          />{" "}
          <kbd aria-hidden="true">Ctrl /</kbd>
        </div>
      </section>
      <div
        role="group"
        aria-label="Filtres des articles"
        className="ds-filters flex flex-wrap gap-2 items-center"
      >
        {products.map((item) => (
          <Button
            aria-pressed={product === item}
            type="button"
            key={item || "all"}
            onClick={() => onProductChange(item)}
          >
            {item || "Tous les produits"}
          </Button>
        ))}
        <select
          aria-label="Type de document"
          value={typeDocument}
          onChange={(e) => onTypeDocumentChange(e.target.value)}
          className="text-xs px-3 py-1.5 rounded-xl border border-slate-200 bg-white"
        >
          <option value="">Tous les types</option>
          <option value="erreur_solution">Erreur et solution</option>
        </select>
      </div>
    </>
  );
}
