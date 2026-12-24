import { useCallback, useEffect, useRef, useState } from "react";
import { Download, Eye, FileText, Paperclip, Trash2, X } from "lucide-react";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { ApiError, userMessage } from "@/services/api-client";
import {
  filenameFromDisposition,
  ticketAttachmentService,
} from "@/services/ticketAttachmentService";
import type { AuthUserRole } from "@/types/auth";
import type { ApiTicketStatus } from "@/types/ticket";
import type {
  AttachmentVisibility,
  TicketAttachment,
} from "@/types/ticketAttachment";
import {
  ATTACHMENT_ACCEPT,
  MAX_ATTACHMENT_SIZE_MB,
  attachmentKind,
  formatFileSize,
  validateAttachment,
} from "@/utils/attachmentUtils";

export function TicketAttachmentsPanel({
  ticketId,
  role,
  status,
  refreshKey,
  onChanged,
}: {
  ticketId: string;
  role: AuthUserRole;
  status: ApiTicketStatus;
  refreshKey: number;
  onChanged: () => void;
}) {
  const [items, setItems] = useState<TicketAttachment[]>([]),
    [page, setPage] = useState(1),
    [pages, setPages] = useState(0),
    [loading, setLoading] = useState(true),
    [error, setError] = useState<unknown>(null);
  const [file, setFile] = useState<File | null>(null),
    [visibility, setVisibility] = useState<AttachmentVisibility>("public"),
    [uploading, setUploading] = useState(false),
    [validationError, setValidationError] = useState<string | null>(null),
    [uploadError, setUploadError] = useState<string | null>(null),
    [success, setSuccess] = useState<string | null>(null),
    [busyId, setBusyId] = useState<string | null>(null),
    [preview, setPreview] = useState<{
      item: TicketAttachment;
      url: string;
    } | null>(null);
  const input = useRef<HTMLInputElement>(null),
    support = role !== "client",
    canUpload = role !== "technician",
    locked = status === "closed";
  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await ticketAttachmentService.list(ticketId, {
        page,
        page_size: 20,
        sort_order: "desc",
      });
      setItems(
        role === "client"
          ? data.items.filter((item) => item.visibility === "public")
          : data.items,
      );
      setPages(data.total_pages);
    } catch (reason) {
      setError(reason);
    } finally {
      setLoading(false);
    }
  }, [ticketId, page, role, refreshKey]);
  useEffect(() => {
    void load();
  }, [load]);
  const choose = (selected: File | null) => {
    setSuccess(null);
    setUploadError(null);
    setValidationError(selected ? validateAttachment(selected) : null);
    setFile(selected);
  };
  const upload = async () => {
    if (uploading || locked) return;
    if (!file) {
      setUploadError("Veuillez sélectionner un fichier avant de l’ajouter.");
      return;
    }
    const validation = validateAttachment(file);
    setValidationError(validation);
    if (validation) return;
    setUploading(true);
    setUploadError(null);
    setSuccess(null);
    try {
      await ticketAttachmentService.upload(
        ticketId,
        file,
        role === "client" ? "public" : visibility,
      );
      setFile(null);
      setValidationError(null);
      setVisibility("public");
      if (input.current) input.current.value = "";
      setSuccess("Pièce jointe ajoutée.");
      await load();
      onChanged();
    } catch (reason) {
      setUploadError(attachmentError(reason, "L’envoi du fichier a échoué."));
    } finally {
      setUploading(false);
    }
  };
  const download = async (item: TicketAttachment) => {
    setBusyId(item.public_id);
    setError(null);
    try {
      const response = await ticketAttachmentService.download(
        ticketId,
        item.public_id,
      );
      saveBlob(
        response.blob,
        filenameFromDisposition(response.headers.get("Content-Disposition")) ||
          item.original_filename,
      );
    } catch (reason) {
      setError(
        new Error(attachmentError(reason, "Le téléchargement a échoué.")),
      );
    } finally {
      setBusyId(null);
    }
  };
  const openImage = async (item: TicketAttachment) => {
    if (!item.mime_type.startsWith("image/")) return;
    setBusyId(item.public_id);
    setError(null);
    try {
      const response = await ticketAttachmentService.download(
        ticketId,
        item.public_id,
      );
      setPreview({ item, url: URL.createObjectURL(response.blob) });
    } catch (reason) {
      setError(
        new Error(
          attachmentError(reason, "Impossible d’ouvrir cette pièce jointe."),
        ),
      );
    } finally {
      setBusyId(null);
    }
  };
  useEffect(
    () => () => {
      if (preview) URL.revokeObjectURL(preview.url);
    },
    [preview],
  );
  const deactivate = async (item: TicketAttachment) => {
    if (
      !window.confirm(
        "Désactiver cette pièce jointe ? Elle ne pourra plus être téléchargée.",
      )
    )
      return;
    setBusyId(item.public_id);
    try {
      await ticketAttachmentService.deactivate(ticketId, item.public_id);
      setSuccess("Pièce jointe désactivée.");
      await load();
      onChanged();
    } catch (reason) {
      setError(reason);
    } finally {
      setBusyId(null);
    }
  };
  return (
    <section className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
      <h2 className="text-xs font-semibold text-slate-600 uppercase tracking-wide flex items-center gap-2">
        <Paperclip size={13} />
        Pièces jointes
      </h2>
      {canUpload &&
        (locked ? (
          <p className="rounded-xl bg-slate-50 p-3 text-xs text-slate-600">
            Ce ticket est fermé. Vous ne pouvez plus ajouter de pièce jointe.
          </p>
        ) : (
          <div
            onDragOver={(event) => event.preventDefault()}
            onDrop={(event) => {
              event.preventDefault();
              if (uploading) return;
              if (event.dataTransfer.files.length !== 1) {
                choose(null);
                if (input.current) input.current.value = "";
                setValidationError("Déposez un seul fichier à la fois.");
                return;
              }
              choose(event.dataTransfer.files[0]);
            }}
            className="tk-drop border border-dashed border-slate-300 rounded-xl p-4 space-y-3"
          >
            <span className="block text-xs font-medium text-slate-700">
              Sélectionner un fichier ou le déposer ici
            </span>
            <input
              ref={input}
              id="attachment-file"
              aria-label="Sélectionner un fichier"
              type="file"
              accept={ATTACHMENT_ACCEPT}
              onChange={(event) => choose(event.target.files?.[0] || null)}
              className="sr-only"
            />
            <div className="flex flex-wrap items-center gap-3">
              <label
                htmlFor="attachment-file"
                className="inline-flex cursor-pointer items-center rounded-xl border border-[#1B4F8A] bg-white px-4 py-2 text-xs font-semibold text-[#1B4F8A] hover:bg-blue-50 focus-within:ring-2 focus-within:ring-blue-300"
              >
                Parcourir les fichiers
              </label>
              <span className="text-xs text-slate-500">
                {file ? file.name : "Aucun fichier sélectionné"}
              </span>
            </div>
            <p className="text-[11px] text-slate-500">
              Formats autorisés : PDF, PNG, JPG, TXT, LOG, CSV, DOCX, XLSX —
              taille maximale {MAX_ATTACHMENT_SIZE_MB} Mo.
            </p>
            {file && (
              <div className="flex items-center justify-between gap-2 bg-slate-50 rounded-lg p-2 text-xs">
                <span className="truncate">
                  {file.name} · {formatFileSize(file.size)}
                </span>
                <button
                  type="button"
                  aria-label="Retirer le fichier"
                  onClick={() => {
                    choose(null);
                    if (input.current) input.current.value = "";
                  }}
                >
                  <X size={14} />
                </button>
              </div>
            )}
            {support && (
              <label className="block text-xs">
                Visibilité{" "}
                <select
                  value={visibility}
                  onChange={(event) =>
                    setVisibility(event.target.value as AttachmentVisibility)
                  }
                  className="ml-2 border rounded p-2"
                >
                  <option value="public">Visible par le client</option>
                  <option value="internal">Fichier interne</option>
                </select>
              </label>
            )}
            {support && visibility === "internal" && (
              <p className="text-xs text-amber-700">
                Ce fichier ne sera pas visible par le client.
              </p>
            )}
            {validationError && (
              <p role="alert" className="text-xs text-red-700">
                {validationError}
              </p>
            )}
            {uploadError && (
              <p role="alert" className="text-xs text-red-700">
                {uploadError}
              </p>
            )}
            {success && (
              <p role="status" className="text-xs text-green-700">
                {success}
              </p>
            )}
            <button
              type="button"
              disabled={uploading}
              onClick={() => void upload()}
              className="bg-[#1B4F8A] text-white px-4 py-2 rounded-xl text-xs disabled:opacity-50"
            >
              {uploading ? "Envoi en cours…" : "Ajouter fichier"}
            </button>
          </div>
        ))}
      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState
          message={
            error instanceof Error && !(error instanceof ApiError)
              ? error.message
              : userMessage(error)
          }
          onRetry={() => void load()}
        />
      ) : items.length === 0 ? (
        <div className="py-6 text-center text-xs text-slate-500">
          <p>Aucune pièce jointe n’a encore été ajoutée.</p>
          {role === "client" && (
            <p className="mt-1">
              Ajoutez une capture d’écran ou un document utile pour aider le
              technicien.
            </p>
          )}
        </div>
      ) : (
        <div className="divide-y">
          {items.map((item) => (
            <article
              key={item.public_id}
              className="py-3 flex items-center gap-3"
            >
              {item.mime_type.startsWith("image/") ? (
                <button
                  aria-label={`Afficher l’aperçu de ${item.original_filename}`}
                  disabled={busyId === item.public_id}
                  onClick={() => void openImage(item)}
                  className="h-10 w-10 rounded-lg bg-blue-50 text-[#1B4F8A] grid place-items-center shrink-0 disabled:opacity-50"
                >
                  <Eye size={18} />
                </button>
              ) : (
                <FileText size={20} className="text-slate-400 shrink-0" />
              )}
              <div className="min-w-0 flex-1">
                <p
                  className="text-xs font-semibold truncate"
                  title={item.original_filename}
                >
                  {item.original_filename}
                </p>
                <p className="text-[11px] text-slate-500">
                  {attachmentKind(item.extension, item.mime_type)} ·{" "}
                  {formatFileSize(item.size_bytes)} ·{" "}
                  {item.uploaded_by.first_name} {item.uploaded_by.last_name} ·{" "}
                  {new Date(item.created_at).toLocaleString("fr-FR")}
                </p>
                {support && (
                  <span
                    className={`text-[10px] ${item.visibility === "internal" ? "text-amber-700" : "text-blue-700"}`}
                  >
                    {item.visibility === "internal"
                      ? "Interne"
                      : "Visible par le client"}
                  </span>
                )}
              </div>
              {item.mime_type.startsWith("image/") && (
                <button
                  disabled={busyId === item.public_id}
                  aria-label={`Ouvrir ${item.original_filename}`}
                  onClick={() => void openImage(item)}
                  className="text-[#1B4F8A] text-xs font-medium disabled:opacity-50"
                >
                  Ouvrir
                </button>
              )}
              <button
                disabled={busyId === item.public_id}
                aria-label={`Télécharger ${item.original_filename}`}
                onClick={() => void download(item)}
                className="text-[#1B4F8A] disabled:opacity-50"
              >
                <Download size={16} />
              </button>
              {role === "admin" && (
                <button
                  disabled={busyId === item.public_id}
                  aria-label={`Désactiver ${item.original_filename}`}
                  onClick={() => void deactivate(item)}
                  className="text-red-600 disabled:opacity-50"
                >
                  <Trash2 size={15} />
                </button>
              )}
            </article>
          ))}
        </div>
      )}
      {pages > 1 && (
        <nav className="flex justify-center gap-3 text-xs">
          <button disabled={page <= 1} onClick={() => setPage((v) => v - 1)}>
            Précédente
          </button>
          <span>
            Page {page} sur {pages}
          </span>
          <button
            disabled={page >= pages}
            onClick={() => setPage((v) => v + 1)}
          >
            Suivante
          </button>
        </nav>
      )}
      {preview && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`Aperçu de ${preview.item.original_filename}`}
          className="fixed inset-0 z-50 bg-slate-950/70 p-6 flex items-center justify-center"
        >
          <div className="relative max-w-5xl max-h-full bg-white rounded-2xl p-3 pt-12 shadow-2xl">
            <button
              autoFocus
              aria-label="Fermer l’aperçu"
              onClick={() => setPreview(null)}
              className="absolute right-3 top-3 z-10 rounded-full bg-white/90 p-2 text-slate-700 shadow"
            >
              <X size={18} />
            </button>
            <img
              src={preview.url}
              alt={preview.item.original_filename}
              className="max-h-[78vh] max-w-full rounded-xl object-contain"
            />
            <button
              type="button"
              onClick={() => void download(preview.item)}
              className="mt-3 ml-auto flex items-center gap-2 rounded-xl bg-[#1B4F8A] px-4 py-2 text-xs font-semibold text-white"
            >
              <Download size={15} />
              Télécharger
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
export function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
export function attachmentError(reason: unknown, fallback: string) {
  if (!(reason instanceof ApiError)) return fallback;
  if (reason.status === 413)
    return `Le fichier dépasse la taille maximale autorisée de ${MAX_ATTACHMENT_SIZE_MB} Mo.`;
  if (reason.status === 415 || reason.code === "INVALID_ATTACHMENT_TYPE")
    return "Ce format de fichier n’est pas autorisé.";
  if (reason.status === 403)
    return "Vous ne pouvez pas ajouter ou consulter ce fichier.";
  if (reason.status === 404)
    return "La pièce jointe est temporairement indisponible.";
  if (reason.status === 409)
    return reason.message || "Cette action n’est plus possible.";
  return userMessage(reason);
}
