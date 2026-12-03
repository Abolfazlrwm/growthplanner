// Typed client for the DRF API the web app already ships (see /api/docs/ on
// the server). Token auth: POST /api/token/ once, then `Authorization: Token …`.
import { API_BASE_URL } from "./config";

export type TaskStatus = "todo" | "in_progress" | "moved" | "done";

export type Tag = { id: number; name: string };
export type SubTask = { id: number; title: string; is_completed: boolean };

export type Task = {
  id: number;
  title: string;
  date: string | null;
  status: TaskStatus | string;
  priority?: string;
  notes?: string | null;
  tags?: Tag[];
  subtasks?: SubTask[];
};

export type Paged<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};

/** status 0 = network failure, 401 = bad credentials/expired token. */
export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init: RequestInit & { token?: string } = {}): Promise<T> {
  const { token, ...rest } = init;
  const headers = new Headers(rest.headers);
  headers.set("Accept", "application/json");
  if (rest.body != null) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Token ${token}`);

  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, { ...rest, headers });
  } catch {
    throw new ApiError(0, "network");
  }
  if (!res.ok) {
    if (res.status === 401) throw new ApiError(401, "unauthorized");
    const text = await res.text().catch(() => "");
    throw new ApiError(res.status, text.slice(0, 300) || `http_${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export async function login(username: string, password: string): Promise<string> {
  const data = await request<{ token: string }>("/api/token/", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
  return data.token;
}

/** Collects list pages up to `max` items so the Today screen sees every task. */
export async function listTasks(token: string, max = 100): Promise<Task[]> {
  const out: Task[] = [];
  let path: string = "/api/tasks/";
  for (let page = 0; page < 5 && out.length < max; page += 1) {
    const data: Paged<Task> = await request<Paged<Task>>(path, { token });
    out.push(...data.results);
    if (!data.next) break;
    path = data.next.replace(API_BASE_URL, "");
  }
  return out;
}

export function createTask(token: string, payload: { title: string; date: string }): Promise<Task> {
  return request<Task>("/api/tasks/", {
    method: "POST",
    token,
    body: JSON.stringify(payload),
  });
}

export function updateTask(
  token: string,
  id: number,
  patch: Partial<Pick<Task, "title" | "status">>,
): Promise<Task> {
  return request<Task>(`/api/tasks/${id}/`, {
    method: "PATCH",
    token,
    body: JSON.stringify(patch),
  });
}
