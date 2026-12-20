export type LLMProvider = "gemini" | "openai";
export interface AISettingsStatus { provider: LLMProvider; api_key_configured: boolean; api_key_masked: string | null; source: "database" | "environment" | "none"; }
export interface AISettingsTestResponse { success: boolean; message: string; }
export interface AISettingsUpdateResponse { success: boolean; provider: LLMProvider; api_key_configured: boolean; }
