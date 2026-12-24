import { lazy, Suspense } from "react";
import { LoadingState } from "@/components/common/LoadingState";
import { Navigate, Route, Routes } from "react-router";
import { PublicLayout } from "@/layouts/PublicLayout";
import { ClientLayout } from "@/layouts/ClientLayout";
import { TechnicianLayout } from "@/layouts/TechnicianLayout";
import { AdminLayout } from "@/layouts/AdminLayout";
import { LoginPage } from "@/pages/public/LoginPage";
import { ForgotPasswordPage } from "@/pages/public/ForgotPasswordPage";
import { AccessDeniedPage } from "@/pages/public/AccessDeniedPage";
import { NotFoundPage } from "@/pages/public/NotFoundPage";
const ClientDashboardPage = lazy(() =>
  import("@/pages/client/ClientDashboardPage").then((module) => ({
    default: module.ClientDashboardPage,
  })),
);
import { ClientTicketsPage } from "@/pages/client/ClientTicketsPage";
import { ClientTicketDetailsPage } from "@/pages/client/ClientTicketDetailsPage";
import { ClientNewTicketPage } from "@/pages/client/ClientNewTicketPage";
import { ClientChatPage } from "@/pages/client/ClientChatPage";
import { ClientArticleDetailsPage } from "@/pages/client/ClientArticleDetailsPage";
import { ClientProfilePage } from "@/pages/client/ClientProfilePage";
const TechnicianDashboardPage = lazy(() =>
  import("@/pages/technician/TechnicianDashboardPage").then((module) => ({
    default: module.TechnicianDashboardPage,
  })),
);
import { TechnicianTicketsPage } from "@/pages/technician/TechnicianTicketsPage";
import { TechnicianTicketDetailsPage } from "@/pages/technician/TechnicianTicketDetailsPage";
import { TechnicianChatPage } from "@/pages/technician/TechnicianChatPage";
import { TechnicianSolutionsPage } from "@/pages/technician/TechnicianSolutionsPage";
import { TechnicianArticleEditorPage } from "@/pages/technician/TechnicianArticleEditorPage";
import { TechnicianArticleReviewPage } from "@/pages/technician/TechnicianArticleReviewPage";
import { TechnicianProfilePage } from "@/pages/technician/TechnicianProfilePage";
const AdminDashboardPage = lazy(() =>
  import("@/pages/admin/AdminDashboardPage").then((module) => ({
    default: module.AdminDashboardPage,
  })),
);
import { AdminUsersPage } from "@/pages/admin/AdminUsersPage";
import { AdminUserDetailsPage } from "@/pages/admin/AdminUserDetailsPage";
import { AdminTicketsPage } from "@/pages/admin/AdminTicketsPage";
import { AdminContentAiPage } from "@/pages/admin/AdminContentAiPage";
import { AdminLogsPage } from "@/pages/admin/AdminLogsPage";
import { AdminSettingsPage } from "@/pages/admin/AdminSettingsPage";
import { AdminProfilePage } from "@/pages/admin/AdminProfilePage";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { TicketDetailView } from "@/components/tickets/TicketDetailView";
import { NotificationsPage } from "@/pages/notifications/NotificationsPage";

export function AppRouter() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/access-denied" element={<AccessDeniedPage />} />
        <Route path="/404" element={<NotFoundPage />} />
      </Route>
      <Route
        path="/client"
        element={
          <ProtectedRoute allowedRoles={["client"]}>
            <ClientLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route
          path="dashboard"
          element={
            <Suspense fallback={<LoadingState />}>
              <ClientDashboardPage />
            </Suspense>
          }
        />
        <Route path="tickets" element={<ClientTicketsPage />} />
        <Route path="tickets/new" element={<ClientNewTicketPage />} />
        <Route path="tickets/:ticketId" element={<ClientTicketDetailsPage />} />
        <Route path="notifications" element={<NotificationsPage />} />
        <Route path="chat" element={<ClientChatPage />} />
        <Route
          path="knowledge"
          element={<Navigate to="/client/chat" replace />}
        />
        <Route path="profile" element={<ClientProfilePage />} />
      </Route>
      <Route
        path="/technician"
        element={
          <ProtectedRoute allowedRoles={["technician"]}>
            <TechnicianLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route
          path="dashboard"
          element={
            <Suspense fallback={<LoadingState />}>
              <TechnicianDashboardPage />
            </Suspense>
          }
        />
        <Route path="tickets" element={<TechnicianTicketsPage />} />
        <Route path="tickets/assigned" element={<TechnicianTicketsPage />} />
        <Route
          path="tickets/:ticketId"
          element={<TechnicianTicketDetailsPage />}
        />
        <Route path="notifications" element={<NotificationsPage />} />
        <Route path="chat" element={<TechnicianChatPage />} />
        <Route path="knowledge" element={<TechnicianSolutionsPage />} />
        <Route
          path="knowledge/new"
          element={<TechnicianArticleEditorPage create />}
        />
        <Route
          path="knowledge/:articleId"
          element={<ClientArticleDetailsPage />}
        />
        <Route
          path="knowledge/:articleId/edit"
          element={<TechnicianArticleEditorPage />}
        />
        <Route
          path="knowledge/:articleId/review"
          element={<TechnicianArticleReviewPage />}
        />
        <Route path="profile" element={<TechnicianProfilePage />} />
      </Route>
      <Route
        path="/admin"
        element={
          <ProtectedRoute allowedRoles={["admin"]}>
            <AdminLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route
          path="dashboard"
          element={
            <Suspense fallback={<LoadingState />}>
              <AdminDashboardPage />
            </Suspense>
          }
        />
        <Route path="users" element={<AdminUsersPage />} />
        <Route path="users/:userId" element={<AdminUserDetailsPage />} />
        <Route path="tickets" element={<AdminTicketsPage />} />
        <Route
          path="tickets/:ticketId"
          element={<TicketDetailView role="admin" />}
        />
        <Route path="notifications" element={<NotificationsPage />} />
        <Route path="knowledge" element={<AdminContentAiPage />} />
        <Route
          path="knowledge/:articleId"
          element={<ClientArticleDetailsPage />}
        />
        <Route path="logs" element={<AdminLogsPage />} />
        <Route path="settings" element={<AdminSettingsPage />} />
        <Route path="profile" element={<AdminProfilePage />} />
      </Route>
      <Route path="/" element={<Navigate to="/login" replace />} />
      <Route path="*" element={<Navigate to="/404" replace />} />
    </Routes>
  );
}
