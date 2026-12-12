import { useCallback, useEffect, useMemo, useState, type ChangeEvent, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { authorsApi, booksApi, publishersApi } from "../api/services";
import { EmptyState, ErrorBanner, Spinner } from "../components/Feedback";
import { Modal } from "../components/Modal";
import type { Author, Book, Publisher } from "../types";

const COVER_PALETTES = [
  ["#7c3f2b", "#b46a4a"],
  ["#2f4b3f", "#5f8a75"],
  ["#3c3a63", "#7470a8"],
  ["#6b4d22", "#b08a4c"],
  ["#5a2c3a", "#9a5b6e"],
  ["#25465c", "#5485a3"],
];

function coverPalette(title: string) {
  let hash = 0;
  for (const char of title) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  return COVER_PALETTES[hash % COVER_PALETTES.length];
}

const emptyForm = {
  title: "",
  author_id: "",
  publisher_id: "",
  genre: "",
  language: "en",
  subject: "",
  translator: "",
  description: "",
};

export function BooksPage() {
  const [books, setBooks] = useState<Book[]>([]);
  const [authors, setAuthors] = useState<Author[]>([]);
  const [publishers, setPublishers] = useState<Publisher[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [query, setQuery] = useState("");
  const [activeQuery, setActiveQuery] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState(emptyForm);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const [newAuthorOpen, setNewAuthorOpen] = useState(false);
  const [newAuthor, setNewAuthor] = useState({ first_name: "", last_name: "" });
  const [newPublisherOpen, setNewPublisherOpen] = useState(false);
  const [newPublisher, setNewPublisher] = useState("");

  const load = useCallback(async () => {
    const [bookList, authorList, publisherList] = await Promise.all([
      booksApi.list(),
      authorsApi.list(),
      publishersApi.list(),
    ]);
    setBooks(bookList);
    setAuthors(authorList);
    setPublishers(publisherList);
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await load();
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Could not load the catalog.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [load]);

  const authorById = useMemo(() => new Map(authors.map((a) => [a.id, a])), [authors]);
  const publisherById = useMemo(() => new Map(publishers.map((p) => [p.id, p])), [publishers]);

  const authorName = (id: string) => {
    const author = authorById.get(id);
    return author ? `${author.first_name} ${author.last_name}` : "Unknown author";
  };

  const runSearch = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    try {
      const q = query.trim();
      const result = q ? await booksApi.search(q) : await booksApi.list();
      setBooks(result);
      setActiveQuery(q);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Search failed.");
    }
  };

  const openCreate = () => {
    setForm({ ...emptyForm, author_id: authors[0]?.id ?? "" });
    setFormError(null);
    setNewAuthorOpen(false);
    setNewPublisherOpen(false);
    setModalOpen(true);
  };

  const createAuthor = async () => {
    if (!newAuthor.first_name.trim() || !newAuthor.last_name.trim()) return;
    try {
      const author = await authorsApi.create({
        first_name: newAuthor.first_name.trim(),
        last_name: newAuthor.last_name.trim(),
      });
      setAuthors((prev) => [...prev, author]);
      setForm((prev) => ({ ...prev, author_id: author.id }));
      setNewAuthor({ first_name: "", last_name: "" });
      setNewAuthorOpen(false);
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Could not create the author.");
    }
  };

  const createPublisher = async () => {
    if (!newPublisher.trim()) return;
    try {
      const publisher = await publishersApi.create(newPublisher.trim());
      setPublishers((prev) => [...prev, publisher]);
      setForm((prev) => ({ ...prev, publisher_id: publisher.id }));
      setNewPublisher("");
      setNewPublisherOpen(false);
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Could not create the publisher.");
    }
  };

  const submitBook = async (event: FormEvent) => {
    event.preventDefault();
    setFormError(null);
    if (!form.author_id) {
      setFormError("Choose or create an author first.");
      return;
    }
    setSaving(true);
    try {
      await booksApi.create({
        title: form.title.trim(),
        author_id: form.author_id,
        publisher_id: form.publisher_id || null,
        genre: form.genre.trim() || null,
        language: form.language.trim() || "en",
        subject: form.subject.trim() || null,
        translator: form.translator.trim() || null,
        description: form.description.trim() || null,
      });
      setModalOpen(false);
      setActiveQuery("");
      setQuery("");
      await load();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Could not add the book.");
    } finally {
      setSaving(false);
    }
  };

  const deleteBook = async (book: Book) => {
    if (!window.confirm(`Remove "${book.title}" from the catalog?`)) return;
    try {
      await booksApi.remove(book.id);
      setBooks((prev) => prev.filter((b) => b.id !== book.id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete the book.");
    }
  };

  const set = (key: keyof typeof form) => (event: ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
    setForm((prev) => ({ ...prev, [key]: event.target.value }));

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Catalog</h1>
          <p className="muted">Every book known to your library.</p>
        </div>
        <button className="button primary" onClick={openCreate}>
          + Add book
        </button>
      </header>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

      <form className="toolbar" onSubmit={runSearch}>
        <input
          className="search-input"
          placeholder="Search by title, genre, subject…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button className="button" type="submit">Search</button>
        {activeQuery && (
          <button
            className="button ghost"
            type="button"
            onClick={async () => {
              setQuery("");
              setActiveQuery("");
              setBooks(await booksApi.list());
            }}
          >
            Clear
          </button>
        )}
      </form>

      {loading ? (
        <Spinner />
      ) : books.length === 0 ? (
        <EmptyState
          icon="▥"
          title={activeQuery ? "No books match that search" : "The catalog is empty"}
          hint={activeQuery ? "Try a different word." : "Add your first book to get started."}
        />
      ) : (
        <div className="book-grid">
          {books.map((book) => {
            const [from, to] = coverPalette(book.title);
            return (
              <article className="book-card" key={book.id}>
                <div className="book-cover" style={{ background: `linear-gradient(145deg, ${from}, ${to})` }}>
                  <span className="book-cover-title">{book.title}</span>
                  <span className="book-cover-author">{authorName(book.author_id)}</span>
                </div>
                <div className="book-card-body">
                  <h3 title={book.title}>{book.title}</h3>
                  <p className="muted small">{authorName(book.author_id)}</p>
                  <div className="chips">
                    {book.genre && <span className="chip">{book.genre}</span>}
                    {book.publisher_id && publisherById.get(book.publisher_id) && (
                      <span className="chip subtle">{publisherById.get(book.publisher_id)!.name}</span>
                    )}
                    <span className="chip subtle">{book.language.toUpperCase()}</span>
                  </div>
                  {book.description && <p className="book-desc">{book.description}</p>}
                </div>
                <button className="book-delete" onClick={() => deleteBook(book)} aria-label={`Delete ${book.title}`}>
                  ✕
                </button>
              </article>
            );
          })}
        </div>
      )}

      <Modal open={modalOpen} title="Add a book" onClose={() => setModalOpen(false)}>
        {formError && <ErrorBanner message={formError} onDismiss={() => setFormError(null)} />}
        <form className="form" onSubmit={submitBook}>
          <label className="field">
            <span>Title *</span>
            <input value={form.title} onChange={set("title")} required maxLength={255} />
          </label>

          <div className="field">
            <span>Author *</span>
            <div className="inline-row">
              <select value={form.author_id} onChange={set("author_id")} required>
                <option value="" disabled>Select an author…</option>
                {authors.map((author) => (
                  <option key={author.id} value={author.id}>
                    {author.first_name} {author.last_name}
                  </option>
                ))}
              </select>
              <button type="button" className="button ghost small" onClick={() => setNewAuthorOpen((v) => !v)}>
                + New
              </button>
            </div>
            {newAuthorOpen && (
              <div className="inline-row nested">
                <input
                  placeholder="First name"
                  value={newAuthor.first_name}
                  onChange={(e) => setNewAuthor((p) => ({ ...p, first_name: e.target.value }))}
                />
                <input
                  placeholder="Last name"
                  value={newAuthor.last_name}
                  onChange={(e) => setNewAuthor((p) => ({ ...p, last_name: e.target.value }))}
                />
                <button type="button" className="button small" onClick={createAuthor}>Add</button>
              </div>
            )}
          </div>

          <div className="field">
            <span>Publisher</span>
            <div className="inline-row">
              <select value={form.publisher_id} onChange={set("publisher_id")}>
                <option value="">No publisher</option>
                {publishers.map((publisher) => (
                  <option key={publisher.id} value={publisher.id}>{publisher.name}</option>
                ))}
              </select>
              <button type="button" className="button ghost small" onClick={() => setNewPublisherOpen((v) => !v)}>
                + New
              </button>
            </div>
            {newPublisherOpen && (
              <div className="inline-row nested">
                <input
                  placeholder="Publisher name"
                  value={newPublisher}
                  onChange={(e) => setNewPublisher(e.target.value)}
                />
                <button type="button" className="button small" onClick={createPublisher}>Add</button>
              </div>
            )}
          </div>

          <div className="form-row">
            <label className="field">
              <span>Genre</span>
              <input value={form.genre} onChange={set("genre")} maxLength={50} />
            </label>
            <label className="field">
              <span>Language</span>
              <input value={form.language} onChange={set("language")} maxLength={50} />
            </label>
          </div>

          <div className="form-row">
            <label className="field">
              <span>Subject</span>
              <input value={form.subject} onChange={set("subject")} maxLength={100} />
            </label>
            <label className="field">
              <span>Translator</span>
              <input value={form.translator} onChange={set("translator")} maxLength={100} />
            </label>
          </div>

          <label className="field">
            <span>Description</span>
            <textarea value={form.description} onChange={set("description")} rows={4} />
          </label>

          <div className="modal-actions">
            <button type="button" className="button ghost" onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="button primary" disabled={saving}>
              {saving ? "Adding…" : "Add book"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
