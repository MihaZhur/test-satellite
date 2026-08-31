import { AlertItem } from "../../entities/alert/model";
import { FileItem } from "../../entities/file/model";
import { API_URL } from "../config";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, { cache: "no-store", ...init });
  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(payload?.detail ?? "Не удалось выполнить запрос");
  }
  return response.json() as Promise<T>;
}

export async function loadDashboard() {
  const [files, alerts] = await Promise.all([
    request<FileItem[]>("/files"),
    request<AlertItem[]>("/alerts"),
  ]);
  return { files, alerts };
}

export function uploadFile(title: string, file: File): Promise<FileItem> {
  const body = new FormData();
  body.append("title", title);
  body.append("file", file);
  return request<FileItem>("/files", { method: "POST", body });
}

export function getDownloadUrl(fileId: string): string {
  return `${API_URL}/files/${fileId}/download`;
}
