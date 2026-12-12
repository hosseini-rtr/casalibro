export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface User {
  id: string;
  username: string;
  phone_number: string | null;
  first_name: string;
  last_name: string;
  birthday: string | null;
  email: string;
  auth_provider: string;
  is_verified: boolean;
  avatar_url: string | null;
}

export interface Author {
  id: string;
  first_name: string;
  last_name: string;
  language: string | null;
  user_id: string | null;
}

export interface Publisher {
  id: string;
  name: string;
}

export interface Book {
  id: string;
  title: string;
  subject: string | null;
  genre: string | null;
  language: string;
  translator: string | null;
  description: string | null;
  author_id: string;
  publisher_id: string | null;
}

export type ReadingStatus = "want_to_read" | "reading" | "read" | "did_not_finish";

export interface LibraryEntry {
  id: string;
  user_id: string;
  book_id: string;
  status: ReadingStatus;
  rating: number | null;
  notes: string | null;
  started_at: string | null;
  finished_at: string | null;
}

export interface MessageResponse {
  message: string;
}
