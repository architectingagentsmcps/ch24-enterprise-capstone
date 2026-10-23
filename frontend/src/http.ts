export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, options);
  if (!response.ok) throw new Error(`HTTP ${response.status}: ${(await response.text()).slice(0, 240)}`);
  return response.json();
}
export function message(error: unknown) {
  return error instanceof Error ? error.message : String(error);
}
export const post = (body: unknown): RequestInit => ({
  method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body),
});
