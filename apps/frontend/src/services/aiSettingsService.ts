import { apiRequest } from "@/services/api-client";
import type { AISettingsStatus, AISettingsTestResponse, AISettingsUpdateResponse, LLMProvider } from "@/types/aiSettings";
const payload = (provider: LLMProvider, apiKey: string) => ({ provider, api_key: apiKey });
export const aiSettingsService = {
  get: () => apiRequest<AISettingsStatus>("/admin/settings/ai"),
  test: (provider: LLMProvider, apiKey: string) => apiRequest<AISettingsTestResponse>("/admin/settings/ai/test", { method: "POST", body: JSON.stringify(payload(provider, apiKey)) }),
  update: (provider: LLMProvider, apiKey: string) => apiRequest<AISettingsUpdateResponse>("/admin/settings/ai", { method: "PUT", body: JSON.stringify(payload(provider, apiKey)) }),
};
