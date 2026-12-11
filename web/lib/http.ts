import { API_URL } from "./config";

export async function request<T>(url: string, options: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${url}`, { ...options, credentials: "include" });
  const body = await response.text();
  return {
    data: body ? JSON.parse(body) : undefined,
    status: response.status,
    headers: response.headers,
  } as T;
}
