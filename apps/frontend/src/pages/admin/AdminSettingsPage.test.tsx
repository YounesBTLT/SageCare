import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AdminSettingsPage } from "@/pages/admin/AdminSettingsPage";
import { aiSettingsService } from "@/services/aiSettingsService";
import { ApiError } from "@/services/api-client";

vi.mock("@/services/aiSettingsService",()=>({aiSettingsService:{get:vi.fn(),test:vi.fn(),update:vi.fn()}}));
const configured={provider:"gemini" as const,api_key_configured:true,api_key_masked:"Clé API configurée",source:"environment" as const};

describe("AdminSettingsPage",()=>{
  beforeEach(()=>{vi.clearAllMocks();vi.mocked(aiSettingsService.get).mockResolvedValue(configured)});
  it("charge un état masqué et laisse le nouveau secret vide",async()=>{render(<AdminSettingsPage/>);expect(screen.getByText(/Chargement/)).toBeInTheDocument();expect(await screen.findByText("Configuration de l'assistant IA")).toBeInTheDocument();expect(screen.getByLabelText("Fournisseur IA")).toHaveValue("gemini");const input=screen.getByLabelText("Nouvelle clé API");expect(input).toHaveValue("");expect(input).toHaveAttribute("type","password");expect(screen.queryByText(/vraie-cle/i)).not.toBeInTheDocument()});
  it("teste positivement et négativement sans exposer la clé",async()=>{vi.mocked(aiSettingsService.test).mockResolvedValueOnce({success:true,message:"Clé API valide."});render(<AdminSettingsPage/>);const input=await screen.findByLabelText("Nouvelle clé API");fireEvent.change(input,{target:{value:"temporary-secret"}});fireEvent.click(screen.getByRole("button",{name:"Tester la connexion"}));expect(await screen.findByText("Clé API valide.")).toBeInTheDocument();vi.mocked(aiSettingsService.test).mockRejectedValueOnce(new ApiError(422,"INVALID_API_KEY","Clé API invalide."));fireEvent.click(screen.getByRole("button",{name:"Tester la connexion"}));expect(await screen.findByText("Clé API invalide.")).toBeInTheDocument();expect(document.body.textContent).not.toContain("temporary-secret")});
  it("enregistre puis efface immédiatement le champ",async()=>{vi.mocked(aiSettingsService.update).mockResolvedValue({success:true,provider:"gemini",api_key_configured:true});render(<AdminSettingsPage/>);const input=await screen.findByLabelText("Nouvelle clé API");fireEvent.change(input,{target:{value:"new-secret-value"}});fireEvent.click(screen.getByRole("button",{name:"Enregistrer"}));await waitFor(()=>expect(input).toHaveValue(""));expect(screen.getByText("La configuration de l'assistant IA a été mise à jour.")).toBeInTheDocument()});
});
