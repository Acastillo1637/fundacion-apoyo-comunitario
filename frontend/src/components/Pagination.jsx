export default function Pagination({ data, page, setPage, busy = false, pageSize = 20, label = 'Paginación' }) {
  if (!data) return null;
  const size = data.page_size || pageSize;
  const total = data.total ?? data.count ?? 0;
  const pages = Math.max(1, Math.ceil(total / size));
  return <nav className="actions pagination-controls" aria-label={label}>
    <button type="button" className="button secondary" disabled={busy || page <= 1} onClick={() => setPage(1)}>Primera</button>
    <button type="button" className="button secondary" disabled={busy || page <= 1} onClick={() => setPage(page - 1)}>Anterior</button>
    <span aria-live="polite">Página {page} de {pages}</span>
    <button type="button" className="button secondary" disabled={busy || page >= pages} onClick={() => setPage(page + 1)}>Siguiente</button>
    <button type="button" className="button secondary" disabled={busy || page >= pages} onClick={() => setPage(pages)}>Última</button>
  </nav>;
}
