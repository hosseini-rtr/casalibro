import { request } from "./client";
import type {
  Author,
  Book,
  LibraryEntry,
  MessageResponse,
  Publisher,
  ReadingStatus,
  TokenPair,
  User,
} from "../types";

// ── Auth ─────────────────────────────────────────────────────────────────────

export const authApi = {
  login: (username: string, password: string) =>
    request<TokenPair>("/auth/login", {
      method: "POST",
      auth: false,
      body: { username, password },
    }),

  register: (data: {
    username: string;
    email: string;
    password: string;
    first_name: string;
    last_name: string;
    phone_number?: string;
    birthday?: string;
  }) =>
    request<TokenPair>("/auth/register", {
      method: "POST",
      auth: false,
      body: data,
    }),

  logout: () => request<MessageResponse>("/auth/logout", { method: "POST" }),

  googleAuthorizationUrl: () =>
    request<{ authorization_url: string; state: string }>("/auth/google/login", {
      auth: false,
    }),
};

// ── Users ────────────────────────────────────────────────────────────────────

export const usersApi = {
  me: () => request<User>("/users/me"),

  updateMe: (data: Partial<Pick<User, "username" | "email" | "first_name" | "last_name" | "phone_number" | "birthday">>) =>
    request<User>("/users/me", { method: "PATCH", body: data }),
};

// ── Authors & publishers ────────────────────────────────────────────────────

export const authorsApi = {
  list: () => request<Author[]>("/users/authors"),
  create: (data: { first_name: string; last_name: string; language?: string }) =>
    request<Author>("/users/authors", { method: "POST", body: data }),
  update: (id: string, data: { first_name?: string; last_name?: string; language?: string }) =>
    request<Author>(`/users/authors/${id}`, { method: "PATCH", body: data }),
  remove: (id: string) =>
    request<void>(`/users/authors/${id}`, { method: "DELETE" }),
};

export const publishersApi = {
  list: () => request<Publisher[]>("/users/publishers"),
  create: (name: string) =>
    request<Publisher>("/users/publishers", { method: "POST", body: { name } }),
  update: (id: string, name: string) =>
    request<Publisher>(`/users/publishers/${id}`, { method: "PATCH", body: { name } }),
  remove: (id: string) =>
    request<void>(`/users/publishers/${id}`, { method: "DELETE" }),
};

// ── Books ───────────────────────────────────────────────────────────────────

export interface BookInput {
  title: string;
  author_id: string;
  publisher_id?: string | null;
  subject?: string | null;
  genre?: string | null;
  language?: string;
  translator?: string | null;
  description?: string | null;
}

export const booksApi = {
  list: () => request<Book[]>("/books"),
  search: (q: string) => request<Book[]>(`/books/search?q=${encodeURIComponent(q)}`),
  get: (id: string) => request<Book>(`/books/${id}`),
  create: (data: BookInput) => request<Book>("/books", { method: "POST", body: data }),
  update: (id: string, data: Partial<BookInput>) =>
    request<Book>(`/books/${id}`, { method: "PATCH", body: data }),
  remove: (id: string) => request<void>(`/books/${id}`, { method: "DELETE" }),
};

// ── Library ─────────────────────────────────────────────────────────────────

export interface LibraryInput {
  user_id: string;
  book_id: string;
  status?: ReadingStatus;
  rating?: number | null;
  notes?: string | null;
  started_at?: string | null;
  finished_at?: string | null;
}

export const libraryApi = {
  forUser: (userId: string) => request<LibraryEntry[]>(`/library/user/${userId}`),
  add: (data: LibraryInput) => request<LibraryEntry>("/library", { method: "POST", body: data }),
  update: (id: string, data: Partial<Omit<LibraryInput, "user_id" | "book_id">>) =>
    request<LibraryEntry>(`/library/${id}`, { method: "PATCH", body: data }),
  remove: (id: string) => request<void>(`/library/${id}`, { method: "DELETE" }),
};
