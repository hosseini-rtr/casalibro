import { useCallback, useEffect, useMemo, useState, type ChangeEvent, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { authorsApi, booksApi, libraryApi } from "../api/services";
import { useAuth } from "../auth/AuthContext";
import { EmptyState, ErrorBanner, Spinner } from "../components/Feedback";
import { Modal } from "../components/Modal";
import type { Author, Book, LibraryEntry, ReadingStatus } from "../types";

const STATUS_META: Record<ReadingStatus, { label: string; icon: string }> = {
  want_to_read: { label: "Want to read", icon: "◌" },
  reading: { label: "Reading", icon: "◐" },
  read: { label: "Read", icon: "●" },
  did_not_finish: { label: "Did not finish", icon: "⊘" },
};

const STATUS_ORDER: ReadingStatus[] = ["want_to_read", "reading", "read", "did_not_finish"];

interface EntryForm {
  book_id: string;
  status: ReadingStatus;
  rating: string;
  notes: string;
  started_at: string;
  finished_at: string;
}

const emptyEntryForm: EntryForm = {
  book_id: "",
  status: "want_to_read",
  rating: "",
  notes: "",
  started_at: "",
  finished_at: "",
};

export function LibraryPage() {
  const { user } = useAuth();
  const [entries, setEntries] = useState<LibraryEntry[]>([]);
  const [books, setBooks] = useState<Book[]>([]);
  const [authors, setAuthors] = useState<Author[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<ReadingStatus | "all">("all");

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<LibraryEntry | null>(null);
  const [form, setForm] = useState<EntryForm>(emptyEntryForm);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!user) return;
    const [entryList, bookList, authorList] = await Promise.all([
      libraryApi.forUser(user.id),
      booksApi.list(),
      authorsApi.list(),
    ]);
    setEntries(entryList);
    setBooks(bookList);
    setAuthors(authorList);
  }, [user]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await load();
      } catch (err) {
        if (!cancelled) setError(err instanceof ApiError ? err.message : "Could not load your library.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [load]);

  const bookById = useMemo(() => new Map(books.map((b) => [b.id, b])), [books]);
  const authorById = useMemo(() => new Map(authors.map((a) => [a.id, a])), [authors]);

  const bookMeta = (bookId: string) => {
    const book = bookById.get(bookId);
    if (!book) return { title: "Unknown book", author: "", genre: undefined };
    const author = authorById.get(book.author_id);
    return {
      title: book.title,
      author: author ? `${author.first_name} ${author.last_name}` : "",
      genre: book.genre,
    };
  };

  const counts = useMemo(() => {
    const result: Record<ReadingStatus, number> = {
      want_to_read: 0,
      reading: 0,
      read: 0,
      did_not_finish: 0,
    };
    for (const entry of entries) result[entry.status] += 1;
    return result;
  }, [entries]);

  const visible = filter === "all" ? entries : entries.filter((entry) => entry.status === filter);

  const availableBooks = useMemo(() => {
    const owned = new Set(entries.map((entry) => entry.book_id));
    if (editing) owned.delete(editing.book_id);
    return books.filter((book) => !owned.has(book.id));
  }, [books, entries, editing]);

  const openAdd = () => {
    setEditing(null);
    setForm({ ...emptyEntryForm, book_id: availableBooks[0]?.id ?? "" });
    setFormError(null);
    setModalOpen(true);
  };

  const openEdit = (entry: LibraryEntry) => {
    setEditing(entry);
    setForm({
      book_id: entry.book_id,
      status: entry.status,
      rating: entry.rating?.toString() ?? "",
      notes: entry.notes ?? "",
      started_at: entry.started_at ?? "",
      finished_at: entry.finished_at ?? "",
    });
    setFormError(null);
    setModalOpen(true);
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!user) return;
    setFormError(null);

    const payload = {
      status: form.status,
      rating: form.rating ? Number(form.rating) : null,
      notes: form.notes.trim() || null,
      started_at: form.started_at || null,
      finished_at: form.finished_at || null,
    };

    setSaving(true);
    try {
      if (editing) {
        const updated = await libraryApi.update(editing.id, payload);
        setEntries((prev) => prev.map((entry) => (entry.id === updated.id ? updated : entry)));
      } else {
        if (!form.book_id) {
          setFormError("Choose a book to add.");
          setSaving(false);
          return;
        }
        const created = await libraryApi.add({ user_id: user.id, book_id: form.book_id, ...payload });
        setEntries((prev) => [created, ...prev]);
      }
      setModalOpen(false);
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Could not save the entry.");
    } finally {
      setSaving(false);
    }
  };

  const quickStatus = async (entry: LibraryEntry, status: ReadingStatus) => {
    try {
      const updated = await libraryApi.update(entry.id, { status });
      setEntries((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update the entry.");
    }
  };

  const remove = async (entry: LibraryEntry) => {
    const { title } = bookMeta(entry.book_id);
    if (!window.confirm(`Remove "${title}" from your library?`)) return;
    try {
      await libraryApi.remove(entry.id);
      setEntries((prev) => prev.filter((item) => item.id !== entry.id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not remove the entry.");
    }
  };

  const set = (key: keyof EntryForm) =>
    (event: ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
      setForm((prev) => ({ ...prev, [key]: event.target.value }));

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>My Library</h1>
          <p className="muted">Hello{user ? `, ${user.first_name}` : ""} — here is where your reading lives.</p>
        </div>
        <button className="button primary" onClick={openAdd} disabled={availableBooks.length === 0 && !editing}>
          + Add to library
        </button>
      </header>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

      <div className="stats">
        <div className="stat">
          <span className="stat-value">{entries.length}</span>
          <span className="stat-label">Total</span>
        </div>
        <div className="stat">
          <span className="stat-value">{counts.reading}</span>
          <span className="stat-label">Reading</span>
        </div>
        <div className="stat">
          <span className="stat-value">{counts.read}</span>
          <span className="stat-label">Finished</span>
        </div>
        <div className="stat">
          <span className="stat-value">{counts.want_to_read}</span>
          <span className="stat-label">Wishlist</span>
        </div>
      </div>

      <div className="tabs">
        <button className={filter === "all" ? "tab active" : "tab"} onClick={() => setFilter("all")}>
          All <span>{entries.length}</span>
        </button>
        {STATUS_ORDER.map((status) => (
          <button
            key={status}
            className={filter === status ? "tab active" : "tab"}
            onClick={() => setFilter(status)}
          >
            {STATUS_META[status].label} <span>{counts[status]}</span>
          </button>
        ))}
      </div>

      {loading ? (
        <Spinner />
      ) : visible.length === 0 ? (
        <EmptyState
          icon="▤"
          title={entries.length === 0 ? "Your library is empty" : "Nothing here yet"}
          hint={
            entries.length === 0
              ? "Add a book from the catalog to start tracking it."
              : "No entries with this status."
          }
        />
      ) : (
        <div className="entry-list">
          {visible.map((entry) => {
            const meta = bookMeta(entry.book_id);
            return (
              <article className="entry" key={entry.id}>
                <div className={`status-dot status-${entry.status}`} title={STATUS_META[entry.status].label} />
                <div className="entry-main">
                  <h3>{meta.title}</h3>
                  <p className="muted small">
                    {meta.author}
                    {meta.genre ? ` · ${meta.genre}` : ""}
                  </p>
                  {entry.notes && <p className="entry-notes">{entry.notes}</p>}
                </div>
                <div className="entry-side">
                  <select
                    className="status-select"
                    value={entry.status}
                    onChange={(e) => quickStatus(entry, e.target.value as ReadingStatus)}
                  >
                    {STATUS_ORDER.map((status) => (
                      <option key={status} value={status}>
                        {STATUS_META[status].label}
                      </option>
                    ))}
                  </select>
                  <div className="rating" aria-label={`Rating: ${entry.rating ?? 0} of 5`}>
                    {[1, 2, 3, 4, 5].map((star) => (
                      <span key={star} className={entry.rating && star <= entry.rating ? "star filled" : "star"}>
                        ★
                      </span>
                    ))}
                  </div>
                  <div className="entry-actions">
                    <button className="button ghost small" onClick={() => openEdit(entry)}>Edit</button>
                    <button className="button danger small" onClick={() => remove(entry)}>Remove</button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}

      <Modal
        open={modalOpen}
        title={editing ? "Edit entry" : "Add to library"}
        onClose={() => setModalOpen(false)}
      >
        {formError && <ErrorBanner message={formError} onDismiss={() => setFormError(null)} />}
        <form className="form" onSubmit={submit}>
          {!editing && (
            <label className="field">
              <span>Book *</span>
              <select value={form.book_id} onChange={set("book_id")} required>
                <option value="" disabled>Select a book…</option>
                {availableBooks.map((book) => (
                  <option key={book.id} value={book.id}>{book.title}</option>
                ))}
              </select>
              {availableBooks.length === 0 && (
                <small className="muted">Every catalog book is already in your library.</small>
              )}
            </label>
          )}

          <div className="form-row">
            <label className="field">
              <span>Status</span>
              <select value={form.status} onChange={set("status")}>
                {STATUS_ORDER.map((status) => (
                  <option key={status} value={status}>{STATUS_META[status].label}</option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Rating</span>
              <select value={form.rating} onChange={set("rating")}>
                <option value="">No rating</option>
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n} value={n}>{"★".repeat(n)}</option>
                ))}
              </select>
            </label>
          </div>

          <div className="form-row">
            <label className="field">
              <span>Started</span>
              <input type="date" value={form.started_at} onChange={set("started_at")} />
            </label>
            <label className="field">
              <span>Finished</span>
              <input type="date" value={form.finished_at} onChange={set("finished_at")} />
            </label>
          </div>

          <label className="field">
            <span>Notes</span>
            <textarea value={form.notes} onChange={set("notes")} rows={4} maxLength={1000} />
          </label>

          <div className="modal-actions">
            <button type="button" className="button ghost" onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="button primary" disabled={saving}>
              {saving ? "Saving…" : editing ? "Save changes" : "Add"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
