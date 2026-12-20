import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { UserProfileView } from "./UserProfileView";
import { userService } from "@/services/userService";

const updateCurrentUser=vi.fn();
const user={public_id:"user-id",email:"client@example.com",first_name:"Ada",last_name:"Lovelace",role:"client" as const,is_active:true,is_verified:true,last_login_at:null,created_at:"2026-01-01",updated_at:"2026-01-01"};
vi.mock("@/features/auth/auth-context",()=>({useAuth:()=>({user,isLoading:false,updateCurrentUser})}));
vi.mock("@/services/userService",()=>({userService:{updateCurrentUser:vi.fn(),changeCurrentUserPassword:vi.fn()}}));

describe("UserProfileView client",()=>{
  beforeEach(()=>{vi.clearAllMocks();vi.mocked(userService.updateCurrentUser).mockResolvedValue({...user,first_name:"Grace"});vi.mocked(userService.changeCurrentUserPassword).mockResolvedValue(undefined)});
  it("met à jour les informations et synchronise la session",async()=>{render(<UserProfileView editable/>);fireEvent.change(screen.getByLabelText("Prénom"),{target:{value:"Grace"}});fireEvent.click(screen.getByRole("button",{name:"Enregistrer les informations"}));await waitFor(()=>expect(userService.updateCurrentUser).toHaveBeenCalledWith({first_name:"Grace",last_name:"Lovelace",email:"client@example.com"}));expect(updateCurrentUser).toHaveBeenCalled();expect(await screen.findByText("Vos informations ont été mises à jour.")).toBeInTheDocument()});
  it("refuse une confirmation différente sans appeler l'API",async()=>{render(<UserProfileView editable/>);fireEvent.change(screen.getByLabelText("Mot de passe actuel"),{target:{value:"OldPassword123"}});fireEvent.change(screen.getByLabelText("Nouveau mot de passe"),{target:{value:"NewPassword123"}});fireEvent.change(screen.getByLabelText("Confirmer le nouveau mot de passe"),{target:{value:"Different123"}});fireEvent.click(screen.getByRole("button",{name:"Modifier le mot de passe"}));expect(await screen.findByText(/confirmation ne correspond pas/i)).toBeInTheDocument();expect(userService.changeCurrentUserPassword).not.toHaveBeenCalled()});
  it("conserve la vue en lecture seule pour les autres rôles",()=>{render(<UserProfileView/>);expect(screen.queryByText("Informations personnelles")).not.toBeInTheDocument();expect(screen.getByText(/modification du profil n’est pas disponible/i)).toBeInTheDocument()});
});
