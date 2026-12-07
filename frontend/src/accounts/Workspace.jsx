import { useEffect, useRef, useState } from 'react';
import { api, readSnapshot } from '../api';
import { SKILL_CATEGORIES, filterCatalog } from '../volunteers/skill-categories';
import NotificationModal from '../components/NotificationModal';
import { Mail, Phone, MapPin, ShieldCheck, LockKeyhole, UserRound, Save, ArrowRight } from 'lucide-react';
import WhatsAppPhoneField from '../volunteers/WhatsAppPhoneField';
import CommuneField from '../volunteers/CommuneField';

export function WorkspaceSummary({ portal, navigate }) {
  const [data, setData] = useState(() => readSnapshot(`workspace-summary/?portal=${portal}`)), [error, setError] = useState('');
  useEffect(() => { setData(readSnapshot(`workspace-summary/?portal=${portal}`)); setError(''); api(`workspace-summary/?portal=${portal}`).then(setData).catch(err => setError(err.message)); }, [portal]);
  return <section aria-label="Resumen del espacio">{error && <NotificationModal variant="error" message={error} onClose={() => setError('')}/>}{!data && !error && <p role="status">Cargando resumen…</p>}<div className="dashboard-cards">{data?.metrics.map(item => <article className="panel info-card" key={item.label}><span className="info-label">{item.label}</span><h2>{item.value}</h2><button className="text-button" onClick={() => navigate(item.target)}>Ver detalle →</button></article>)}</div></section>;
}

export function StaffProfile({ user, setUser, onSecurity }) {
  const [account, setAccount] = useState(() => readSnapshot('account-profile/'));
  const [error, setError] = useState(''), [message, setMessage] = useState(''), [busy, setBusy] = useState(false);
  const [attempt, setAttempt] = useState(0), loadVersion = useRef(0);
  useEffect(() => {
    let active = true; const version = ++loadVersion.current;
    api('account-profile/').then(data => { if (active && version === loadVersion.current) setAccount(data); })
      .catch(err => { if (active && version === loadVersion.current) setError(err.message); });
    return () => { active = false; };
  }, [attempt]);
  const person = account || user;
  const name = `${person.first_name || ''} ${person.last_name || ''}`.trim();
  const initials = `${person.first_name?.[0] || ''}${person.last_name?.[0] || ''}`.toUpperCase() || 'AC';
  const portalNames = {administration:'Administración general', operations:'Secretaría y operaciones', volunteer:'Voluntario', requester:'Solicitante'};
  const roles = user.roles?.length ? user.roles : (user.available_portals || []).map(role => portalNames[role] || role);
  async function save(event) {
    event.preventDefault(); setBusy(true); setError(''); setMessage('');
    const body = { ...Object.fromEntries(new FormData(event.currentTarget)), revision: account.management_revision };
    loadVersion.current++;
    try {
      const result = await api('account-profile/', { method:'PATCH', body:JSON.stringify(body) });
      setAccount(result); setUser(result); setMessage('Tu información personal y de contacto se guardó correctamente.');
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  return <div className="staff-account">
    <section className="panel staff-account-hero" aria-label="Resumen de tu cuenta">
      <span className="staff-account-avatar" aria-hidden="true">{initials}</span>
      <div className="staff-account-identity"><span className="eyebrow">Tu espacio en la fundación</span><h2>{name || 'Mi cuenta'}</h2><p><Mail size={16}/>{person.email}</p>
        <div className="staff-account-roles">{roles.map(role => <span className="pill" key={role}><ShieldCheck size={14}/>{role}</span>)}{!roles.length && <span className="pill">Cuenta de la comunidad</span>}</div>
      </div><span className="staff-account-private"><LockKeyhole size={16}/>Información privada</span>
    </section>
    {error && <NotificationModal variant="error" message={error} onClose={() => setError('')}/>}
    {message && <NotificationModal message={message} onClose={() => setMessage('')}/>}
    {!account && <section className="panel"><p role="status">Cargando tus datos de contacto…</p>{error && <button className="button secondary" onClick={() => {setError('');setAttempt(value => value+1);}}>Reintentar</button>}</section>}
    {account && <div className="staff-account-grid"><section className="panel staff-account-editor">
      <div className="staff-account-section"><UserRound size={22}/><div><h2>Información personal</h2><p>Mantén tu ficha actualizada para facilitar la coordinación.</p></div></div>
      <form onSubmit={save}><fieldset className="form-fieldset" disabled={busy}>
        <div className="form-row"><label className="field">Nombre<input name="first_name" defaultValue={account.first_name} maxLength={80} required autoComplete="given-name"/></label><label className="field">Apellido<input name="last_name" defaultValue={account.last_name} maxLength={80} required autoComplete="family-name"/></label></div>
        <label className="field">Correo electrónico<input type="email" value={account.email} readOnly autoComplete="email"/><small>Tu correo también es tu acceso a la plataforma.</small></label>
        <div className="staff-account-section staff-account-contact-heading"><Phone size={22}/><div><h3>Contacto y ubicación</h3><p>Indica cómo puede ubicarte el equipo.</p></div></div>
        <div className="form-row"><WhatsAppPhoneField defaultValue={account.contact.phone}/><CommuneField initialValue={account.contact.commune}/></div>
        <label className="field">Dirección o referencia <span className="help">(opcional)</span><input name="address" defaultValue={account.contact.address} maxLength={200} autoComplete="street-address" placeholder="Calle, número, oficina o referencia"/><small>Dato privado de contacto. No se publica ni cambia tu ubicación del mapa de voluntarios.</small></label>
        <div className="staff-account-save"><span><LockKeyhole size={15}/>Solo tú puedes editar estos datos desde tu cuenta.</span><button className="button primary" disabled={busy}><Save size={17}/>{busy ? 'Guardando…' : 'Guardar cambios'}</button></div>
      </fieldset></form>
    </section><aside className="staff-account-aside"><section className="panel staff-account-summary"><h2>Tu ficha de contacto</h2><p>Información guardada en tu cuenta.</p>
      <dl><div><dt><Mail size={18}/>Correo electrónico</dt><dd><a href={`mailto:${account.email}`}>{account.email}</a></dd></div>
        <div><dt><Phone size={18}/>Celular</dt><dd>{account.contact.phone ? <a href={`tel:${account.contact.phone}`}>{account.contact.phone.replace(/^(\+56)(9)(\d{4})(\d{4})$/, '$1 $2 $3 $4')}</a> : 'Sin registrar'}</dd></div>
        <div><dt><MapPin size={18}/>Dirección y comuna</dt><dd>{account.contact.address || 'Sin dirección registrada'}<span>{account.contact.commune || 'Comuna pendiente'}</span></dd></div></dl>
    </section><section className="panel staff-account-security"><ShieldCheck size={27}/><h3>Cuida tu acceso</h3><p>Administra tu contraseña, correo de acceso y segundo factor desde Seguridad de cuenta.</p>{onSecurity && <button className="button secondary" type="button" onClick={onSecurity}>Seguridad de cuenta<ArrowRight size={16}/></button>}</section></aside></div>}
  </div>;
}

export function Catalogs() {
  const [kind, setKind] = useState('skills'), [data, setData] = useState(() => readSnapshot('management/catalogs/skills/')), [selected, setSelected] = useState(null), [editing, setEditing] = useState(false), [error, setError] = useState(''), [busy, setBusy] = useState(false);
  const [query, setQuery] = useState('');
  const loadVersion = useRef(0), pendingLoad = useRef(null), currentKind = useRef(kind);
  currentKind.current = kind;
  async function load() {
    const version = ++loadVersion.current;
    pendingLoad.current?.abort();
    const controller = new AbortController(); pendingLoad.current = controller;
    setError('');
    try { const result = await api(`management/catalogs/${kind}/`,{signal:controller.signal}); if (version === loadVersion.current && currentKind.current === kind) setData(result); }
    catch (err) { if (err.name !== 'AbortError' && version === loadVersion.current && currentKind.current === kind) setError(err.message); }
  }
  useEffect(() => { setData(readSnapshot(`management/catalogs/${kind}/`)); setEditing(false); load(); return () => { loadVersion.current++; pendingLoad.current?.abort(); }; }, [kind]);
  async function save(event) {
    event.preventDefault(); setBusy(true); setError('');
    const form = new FormData(event.currentTarget);
    const body = { name: form.get('name'), description: form.get('description'), is_active: form.has('is_active'), required_documents: form.getAll('required_documents').map(Number), ...(kind === 'professions' ? {kind: form.get('kind')} : {}), ...(kind === 'skills' ? { category: form.get('category') } : {}), ...(selected ? { id: selected.id, revision:selected.revision } : {}) };
    try { await api(`management/catalogs/${kind}/`, { method: selected ? 'PUT' : 'POST', body: JSON.stringify(body) }); if (currentKind.current !== kind) return; setEditing(false); await load(); }
    catch (err) { if (currentKind.current === kind) setError(err.message); } finally { setBusy(false); }
  }
  return <section className="stack catalogs-page"><section className="panel"><div className="panel-heading"><h2>Catálogos de la fundación</h2><button className="button primary" onClick={() => { setSelected(null); setEditing(true); }}>Nueva entrada</button></div><label className="field">Catálogo<select value={kind} onChange={e => setKind(e.target.value)}><option value="skills">Habilidades</option><option value="professions">Profesiones y oficios</option><option value="documents">Tipos de documento</option></select></label></section>
    {error && <NotificationModal variant="error" message={error} onClose={() => setError('')}/>}
    {editing ? <section className="panel" aria-labelledby="catalog-editor-title">
      <h2 id="catalog-editor-title">{selected ? 'Editar entrada del catálogo' : 'Crear entrada del catálogo'}</h2>
      <p>Configura la información y los requisitos de esta entrada. Guardar aplica los cambios al catálogo seleccionado.</p>
      <form onSubmit={save} key={`${kind}-${selected?.id || 'new'}`}><fieldset className="form-fieldset" disabled={busy}><label className="field">Nombre<input name="name" maxLength={100} defaultValue={selected?.name || ''} required/></label>{kind === 'skills' && <label className="field">Categoría<select name="category" defaultValue={selected?.category || 'community'}>{SKILL_CATEGORIES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>}{kind === 'professions' && <label className="field">Tipo de formación<select name="kind" defaultValue={selected?.kind || 'professional'}><option value="professional">Carrera profesional</option><option value="technical">Título técnico</option>{selected?.kind === 'other' && <option value="other">Otro oficio declarado</option>}</select><small>Las carreras profesionales y técnicas siempre requieren respaldo de título. El sistema conserva ese requisito automáticamente.</small></label>}<label className="field">Descripción<textarea name="description" maxLength={500} defaultValue={selected?.description || ''}/></label><label className="checkbox"><input type="checkbox" name="is_active" defaultChecked={selected?.is_active ?? true}/>Disponible para nuevas selecciones</label>{kind !== 'documents' && <fieldset><legend>Documentos requeridos</legend>{data?.documents.map(item => <label className="checkbox" key={item.id}><input name="required_documents" type="checkbox" value={item.id} defaultChecked={selected?.required_documents.includes(item.id)}/>{item.name}</label>)}</fieldset>}<div className="actions"><button className="button primary" disabled={busy}>Guardar</button><button className="button secondary" type="button" onClick={() => setEditing(false)}>Cancelar</button></div></fieldset></form>
    </section> : <section className="panel" aria-labelledby="catalog-list-title">
      <h2 id="catalog-list-title">Entradas del catálogo</h2>
      <p>Consulta las opciones registradas y selecciona Editar para actualizar una entrada.</p>
      <label className="field catalog-admin-search">Buscar en el catálogo<input type="search" value={query} placeholder="Nombre o descripción…" onChange={event => setQuery(event.target.value)}/></label>
      <div className="catalog-admin-grid">{data?.results.length > 0 && filterCatalog(data.results, query, false, []).length === 0 && <p role="status">No hay coincidencias con tu búsqueda.</p>}{data?.results.length === 0 && <p>Este catálogo todavía no tiene entradas.</p>}{data && filterCatalog(data.results, query, false, []).map(item => <article className="catalog-admin-card" key={item.id}><div className="panel-heading"><strong>{item.name}</strong><span className={`status ${item.is_active ? 'validated' : 'cancelled'}`}>{item.is_active ? 'Activo' : 'Inactivo'}</span></div>{kind === 'skills' && <span className="catalog-count">{SKILL_CATEGORIES.find(([value]) => value === item.category)?.[1] || 'Comunidad y acompañamiento'}</span>}<p>{item.description}</p><button className="button secondary" onClick={() => { setSelected(item); setEditing(true); }}>Editar</button></article>)}</div>
    </section>}
  </section>;
}
