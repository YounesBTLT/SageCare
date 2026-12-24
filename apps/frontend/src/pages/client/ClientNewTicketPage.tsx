import { useState } from "react";
import { ArrowLeft, Paperclip, Send, X, FileText, Check } from "lucide-react";
import { useLocation, useNavigate, Link } from "react-router";
import { ticketService } from "@/services/ticketService";
import { ticketAttachmentService } from "@/services/ticketAttachmentService";
import { userMessage } from "@/services/api-client";
import {
  ATTACHMENT_ACCEPT,
  formatFileSize,
  validateAttachment,
  MAX_ATTACHMENT_SIZE_MB,
} from "@/utils/attachmentUtils";
import { returnPath } from "@/components/tickets/TicketProgress";
import "@/components/tickets/tickets.css";

export function ClientNewTicketPage() {
  const navigate = useNavigate();
  const back = returnPath(useLocation().state?.back, "client");
  const [form, setForm] = useState({
    title: "",
    description: "",
    product: "",
    category: "",
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [created, setCreated] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const validation = file && validateAttachment(file);
  const choose = (f: File | null) => {
    if (!busy) {
      setFile(f);
      setError("");
    }
  };
  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (busy || validation) return;
    if (
      !created &&
      (form.title.trim().length < 3 || form.description.trim().length < 10)
    ) {
      setError(
        "Saisissez au moins 3 caractères pour le titre et 10 pour la description, hors espaces de début et de fin.",
      );
      return;
    }
    setBusy(true);
    setError("");
    let id = created;
    try {
      if (!id) {
        const t = await ticketService.create({
          title: form.title.trim(),
          description: form.description.trim(),
          product: form.product.trim() || null,
          category: form.category.trim() || null,
        });
        id = t.public_id;
        setCreated(id);
      }
      if (file) await ticketAttachmentService.upload(id, file, "public");
      navigate("/client/tickets/" + id, { replace: true, state: { back } });
    } catch (e) {
      setError(
        (id ? "Ticket créé. Le fichier n’a pas pu être ajouté. " : "") +
          userMessage(e),
      );
    } finally {
      setBusy(false);
    }
  }
  const fields = [
    ["title", "Titre", 255, "Ex. Impossible de valider une facture"],
    ["product", "Produit", 255, "Ex. Sage 100"],
    ["category", "Catégorie", 100, "Ex. Facturation"],
  ] as const;
  const field = ([key, label, max, placeholder]: (typeof fields)[number]) => (
    <label key={key}>
      {label}
      {key === "title" && " *"}
      <input
        className="border"
        required={key === "title"}
        minLength={key === "title" ? 3 : undefined}
        maxLength={max}
        value={form[key]}
        placeholder={placeholder}
        onChange={(e) => setForm({ ...form, [key]: e.target.value })}
      />
    </label>
  );
  return (
    <div className="tk-create p-6 max-w-6xl">
      <Link to={back} className="tk-link">
        <ArrowLeft size={15} />
        Mes tickets
      </Link>
      <h1 className="text-xl font-bold">Créer un ticket</h1>
      <p>Les champs marqués d’un astérisque sont obligatoires.</p>
      <div className="tk-columns">
        <form onSubmit={submit}>
          <fieldset disabled={busy || !!created}>
            {field(fields[0])}
            <label>
              Description détaillée *
              <textarea
                className="border"
                value={form.description}
                onChange={(e) =>
                  setForm({ ...form, description: e.target.value })
                }
                required
                minLength={10}
                maxLength={10000}
                rows={7}
                placeholder="Que faisiez-vous ? Précisez les étapes, le résultat attendu et le message d’erreur éventuel."
              />
            </label>
            <div className="tk-line">
              <small>10 caractères minimum</small>
              <small>{form.description.length} / 10 000</small>
            </div>
            <div className="tk-fields">
              {field(fields[1])}
              {field(fields[2])}
            </div>
          </fieldset>
          <div
            className="tk-drop"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              if (busy) return;
              if (e.dataTransfer.files.length !== 1) {
                choose(null);
                setError("Sélectionnez un seul fichier.");
                return;
              }
              choose(e.dataTransfer.files[0]);
            }}
          >
            <label>
              <input
                className="sr-only"
                type="file"
                disabled={busy}
                accept={ATTACHMENT_ACCEPT}
                onChange={(e) => {
                  choose(e.target.files?.[0] ?? null);
                  e.target.value = "";
                }}
              />
              <Paperclip size={17} />
              {file
                ? "Changer le fichier"
                : "Joindre un fichier ou le déposer ici"}
            </label>
            {file ? (
              <div className="tk-row">
                {file.name} · {formatFileSize(file.size)}
                <button
                  type="button"
                  aria-label="Retirer le fichier"
                  disabled={busy}
                  onClick={() => choose(null)}
                >
                  <X size={16} />
                </button>
              </div>
            ) : (
              <small>
                {MAX_ATTACHMENT_SIZE_MB} Mo maximum · PDF, images, documents et
                journaux
              </small>
            )}
          </div>
          {created && !busy && (
            <p role="status">
              Le ticket existe déjà. Vous pouvez relancer uniquement l’envoi du
              fichier.
            </p>
          )}
          {(error || validation) && <p role="alert">{validation || error}</p>}
          <div className="tk-line">
            {!busy && (
              <Link
                className="tk-link"
                to={created ? "/client/tickets/" + created : back}
              >
                {created ? "Voir le ticket" : "Annuler"}
              </Link>
            )}
            <button
              className="tk-btn tk-primary"
              disabled={busy || !!validation}
            >
              <Send size={16} />
              {busy
                ? created
                  ? "Envoi du fichier…"
                  : "Création…"
                : created
                  ? file
                    ? "Réessayer l’envoi"
                    : "Continuer"
                  : "Créer le ticket"}
            </button>
          </div>
        </form>
        <aside>
          <FileText size={23} />
          <h2>Facilitez le diagnostic</h2>
          {[
            "Indiquez la version du produit et le module concerné.",
            "Recopiez le code d’erreur exact et précisez ce qui est bloqué.",
            "Masquez les données confidentielles sur les captures d’écran.",
          ].map((s) => (
            <p key={s}>
              <Check size={16} />
              {s}
            </p>
          ))}
          <Link
            className="tk-link"
            to="/client/chat"
            target="_blank"
            rel="noopener"
          >
            Consulter l’assistant IA ↗
          </Link>
        </aside>
      </div>
    </div>
  );
}
