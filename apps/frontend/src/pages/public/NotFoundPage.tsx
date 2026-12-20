import { Link } from "react-router"; import { PlaceholderPage } from "@/components/common/PlaceholderPage";
export function NotFoundPage() { return <PlaceholderPage title="Page introuvable" description="L’adresse demandée n’existe pas dans SageCare."><Link className="inline-block mt-5 text-sm font-semibold text-[#1B4F8A] hover:underline" to="/login">Revenir à l’accueil</Link></PlaceholderPage>; }
