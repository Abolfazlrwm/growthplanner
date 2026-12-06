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
  /** Present when the task is a habit occurrence generated server-side. */
  habit?: number | null;
  tags?: Tag[];
  subtasks?: SubTask[];
};

export type Habit = {
  id: number;
  title: string;
  goal: number | null;
  /** 0=Saturday..6=Friday. */
  weekdays: number[];
  start_time: string | null;
  end_time: string | null;
  priority: string;
  active: boolean;
  starts_on: string | null;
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
  const data = await request<{ token: string; expires_at: string | null }>("/api/token/", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
  return data.token;
}

/** Invalidates the token on the server (sign out). Best effort: offline still signs out locally. */
export async function revokeToken(token: string): Promise<void> {
  try {
    await request<void>("/api/token/revoke/", { method: "POST", token });
  } catch {
    // An already-invalid token or no network: the local copy is cleared regardless.
  }
}

/** Walks the paginated list endpoint up to `max` items. */
async function listAll<T>(basePath: string, token: string, max = 100): Promise<T[]> {
  const out: T[] = [];
  let path: string = basePath;
  for (let page = 0; page < 5 && out.length < max; page += 1) {
    const data: Paged<T> = await request<Paged<T>>(path, { token });
    out.push(...data.results);
    if (!data.next) break;
    path = data.next.replace(API_BASE_URL, "");
  }
  return out;
}

export type TaskFilters = {
  /** Exactly this day (YYYY-MM-DD). The server also generates that day's habit tasks. */
  date?: string;
  status?: string;
};

/** Lists tasks filtered server-side; always pass a date for day screens. */
export function listTasks(token: string, filters: TaskFilters = {}, max = 100): Promise<Task[]> {
  const query = Object.entries(filters)
    .filter(([, value]) => value)
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
    .join("&");
  return listAll<Task>(query ? `/api/tasks/?${query}` : "/api/tasks/", token, max);
}

export const listHabits = (token: string, max = 100): Promise<Habit[]> =>
  listAll<Habit>("/api/habits/", token, max);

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
