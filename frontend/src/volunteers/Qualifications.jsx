import { useEffect, useState } from 'react';
import { Award, BookOpen, Check, RefreshCw } from 'lucide-react';
import { api, readSnapshot } from '../api';
import { filterCatalog, groupSkills } from './skill-categories';
import NotificationModal from '../components/NotificationModal';

export default function Qualifications() {
  const [catalogs, setCatalogs] = useState(() => readSnapshot('volunteer/catalogs/'));
  const [selection, setSelection] = useState(() => readSnapshot('volunteer/qualifications/'));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  async function load() {
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const [catalog, current] = await Promise.all([
        api('volunteer/catalogs/'), api('volunteer/qualifications/'),
      ]);
      setCatalogs(catalog);
      setSelection(current);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => { load(); }, []);

  function toggle(group, id) {
    setMessage('');
    setSelection(current => ({
      ...current,
      [group]: current[group].includes(id)
        ? current[group].filter(item => item !== id)
        : [...current[group], id],
    }));
  }

  async function save(event) {
    event.preventDefault();
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const result = await api('volunteer/qualifications/', {
        method: 'PUT',
        body: JSON.stringify({
          revision: selection.revision,
          skills: selection.skills,
          professions: selection.professions,
          other_trade: selection.other_trade || '',
          without_university_degree: !!selection.without_university_degree,
        }),
      });
      setSelection(result);
      setMessage('Tus habilidades y profesiones se guardaron correctamente.');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return <section className="panel qualifications-panel" aria-busy={busy}>
    <div className="panel-heading">
      <h2>Lo que puedes aportar</h2>
      <button className="text-button" type="button" disabled={busy} onClick={load}>
        <RefreshCw size={15}/> Recargar
      </button>
    </div>
    <p className="section-description">Selecciona tus habilidades y profesiones u oficios. Podrás modificarlos cuando lo necesites.</p>
    <div className="notice"><BookOpen size={19}/><p>La información es declarada por ti. Seleccionar una profesión o habilidad no la acredita: el equipo deberá revisar los documentos requeridos.</p></div>
    {busy && !selection && <p role="status">Cargando tu información…</p>}
    {error && <NotificationModal variant="error" message={error} onClose={() => setError('')}/>}
    {message && (<NotificationModal message={message} onClose={() => setMessage('')}/>)}
    {selection && catalogs && <form onSubmit={save}>
      <fieldset disabled={busy} className="form-fieldset">
        <CatalogChoices title="Habilidades" icon={<Award size={19}/>} group="skills" entries={catalogs.skills} selected={selection.skills} onToggle={toggle}/>
        <label className="checkbox"><input type="checkbox" checked={!!selection.without_university_degree} onChange={event => { setMessage(''); setSelection({ ...selection, without_university_degree: event.target.checked }); }}/>Sin carrera universitaria</label>
        <p className="help">Puedes aportar tus habilidades, un título técnico o un oficio. No necesitas una carrera universitaria para participar.</p>
        <CatalogChoices title="Profesiones y oficios" icon={<BookOpen size={19}/>} group="professions" entries={[...catalogs.professions].sort((a, b) => Number(a.kind === 'other') - Number(b.kind === 'other') || a.name.localeCompare(b.name, 'es'))} selected={selection.professions} onToggle={toggle}/>
        {catalogs.professions.some(entry => entry.kind === 'other' && selection.professions.includes(entry.id)) && <label className="field">¿Cuál es tu oficio?<input name="other_trade" value={selection.other_trade || ''} maxLength={100} required placeholder="Por ejemplo: carpintería o jardinería" onChange={event => setSelection({ ...selection, other_trade: event.target.value })}/></label>}
        <div className="form-actions"><span className="help">Guardar actualiza tu declaración, no su validación documental.</span><button className="button primary" disabled={busy}>{busy ? 'Guardando…' : 'Guardar selección'}<Check size={17}/></button></div>
      </fieldset>
    </form>}
  </section>;
}

function CatalogChoices({ title, icon, group, entries, selected, onToggle }) {
  const [query, setQuery] = useState('');
  const [onlySelected, setOnlySelected] = useState(false);
  const filtered = filterCatalog(entries, query, onlySelected, selected);
  const groups = group === 'skills' ? groupSkills(filtered) : [{ id: 'professions', label: '', entries: filtered }];
  return <fieldset className="catalog-section">
    <legend>{icon}{title}</legend>
    <div className="catalog-tools"><label className="field">Buscar {title.toLocaleLowerCase('es')}<input type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder="Escribe una palabra…"/></label><label className="checkbox"><input type="checkbox" checked={onlySelected} onChange={event => setOnlySelected(event.target.checked)}/>Ver solo mi selección</label><span className="catalog-count" aria-live="polite">{selected.length} seleccionadas · {filtered.length} disponibles en esta vista</span></div>
    {entries.length === 0 ? <div className="empty-state"><p>El equipo todavía no ha publicado opciones en este catálogo.</p></div> : filtered.length === 0 ? <p role="status" className="empty-state">No hay coincidencias. Cambia la búsqueda o desactiva el filtro de selección.</p> : groups.map(category => <section className="skill-category" key={category.id}>{category.label && <h3>{category.label}<span>{category.entries.length}</span></h3>}<div className="catalog-grid">{category.entries.map(entry => {
      const checked = selected.includes(entry.id);
      return <label className={`catalog-option ${checked ? 'selected' : ''}`} key={entry.id}>
        <input type="checkbox" checked={checked} disabled={!entry.is_active && !checked} onChange={() => onToggle(group, entry.id)}/>
        <span><strong>{entry.name}</strong>{!entry.is_active && <span className="inactive-label">Desactivada: puedes conservarla o quitarla.</span>}{entry.description && <span className="help">{entry.description}</span>}{entry.required_documents.length > 0 && <span className="document-hint">Requiere: {entry.required_documents.map(document => document.name).join(', ')}.</span>}</span>
      </label>;
    })}</div></section>)}
  </fieldset>;
}
