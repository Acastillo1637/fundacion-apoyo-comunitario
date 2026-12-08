import Pagination from '../components/Pagination';
import { useEffect, useRef, useState } from 'react';
import { ArrowLeft, Check, Plus, RefreshCw, Trash2 } from 'lucide-react';
import { api, readSnapshot } from '../api';
import LocationPicker from '../maps/LocationPicker';
import ListFilters from './ListFilters';
import { emptyFilters, requestStates, eventStates, operationPath } from './list-filters';
import { EventLocation } from '../maps/LocationSettings';
import { CalendarDays as ScheduleIcon, MessageSquare, MapPin, ShieldCheck } from 'lucide-react';
import NotificationModal, { showValidation } from '../components/NotificationModal';
import ConfirmationModal from '../components/ConfirmationModal';

const requestLabels = { pending: 'Pendiente', in_review: 'En revisión', approved: 'Aprobada', rejected: 'Rechazada' };
const eventLabels = { draft: 'Borrador', open: 'Abierto', finished: 'Finalizado', cancelled: 'Cancelado' };

export default function Operations() {
  const [section, setSection] = useState('requests');
  const [filters, setFilters] = useState(emptyFilters);
  const listVersion = useRef(0);
  const creationRequest = useRef(null);
  const [data, setData] = useState(() => readSnapshot('activities/operations/requests/?page=1&compact=1'));
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState(null);
  const [options, setOptions] = useState(() => readSnapshot('activities/operations/options/'));
  const [mode, setMode] = useState('detail');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [pending, setPending] = useState(null);

  async function load() {
    const version = ++listVersion.current;
    setBusy(true); setError('');
    try {
      const [list, catalogs] = await Promise.all([
        api(operationPath(section,page,filters)), options || api('activities/operations/options/'),
      ]);
      if (version === listVersion.current) { setData(list); setOptions(catalogs); }
    } catch (err) { if (version === listVersion.current) setError(err.message); }
    finally { if (version === listVersion.current) setBusy(false); }
  }
  useEffect(() => { setSelected(null); setData(readSnapshot(operationPath(section,page,filters))); setMessage(''); load(); return () => { listVersion.current++; }; }, [section, page, filters]);

  async function open(id) {
    setBusy(true); setError(''); setMode('detail'); setMessage('');
    try { setSelected(await api(`activities/operations/${section}/${id}/`)); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function transition(status, reason, confirmed = false) {
    if (!confirmed) { setError(''); setMessage(''); setPending({title:section === 'events' && status === 'open' ? '¿Publicar convocatoria?' : '¿Cambiar estado?', message:`Se registrará el estado «${(section === 'events' ? eventLabels : requestLabels)[status]}». ${status === 'cancelled' ? 'Se notificará a sus participantes.' : ''}`, run:() => transition(status,reason,true)}); return; }
    setBusy(true); setError(''); setMessage('');
    try {
      const result = await api(`activities/operations/${section}/${selected.id}/transition/`, {
        method: 'POST', body: JSON.stringify({ status, reason, revision: selected.revision }),
      });
      setSelected(result);
      setMessage('Cambio de estado registrado.');
      setData(await api(operationPath(section,page,filters)));
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function saveInformation(body) {
    setBusy(true); setError(''); setMessage('');
    try {
      const result = await api(`activities/operations/events/${selected.id}/`, { method: 'PATCH', body: JSON.stringify({ ...body, revision: selected.revision }) });
      setSelected(result); setData(await api(operationPath(section,page,filters))); setMessage('Información actualizada. Si cambió el título o la descripción pública, se generaron los avisos correspondientes.'); return true;
    } catch (err) { setError(err.message); return false; }
    finally { setBusy(false); }
  }

  async function saveEvent(body, confirmed = false) {
    if (!confirmed) { setError(''); setMessage(''); setPending({title:selected.status === 'open' && section === 'events' ? '¿Guardar nuevas condiciones?' : '¿Guardar borrador?', message:selected.status === 'open' && section === 'events' ? 'Se liberarán los cupos y las personas deberán aceptar nuevamente las condiciones.' : 'La planificación se guardará como borrador. No se publicará ni se enviarán invitaciones.', run:() => saveEvent(body,true)}); return; }
    setBusy(true); setError(''); setMessage('');
    try {
      const creating = section === 'requests';
      const logistical = !creating && selected.status === 'open';
      const url = creating ? `activities/operations/requests/${selected.id}/events/` : `activities/operations/events/${selected.id}/${logistical ? "logistics/" : ""}`;
      if (creating && creationRequest.current?.source !== selected.id) {
        const storageKey = `fac:event-create:${selected.id}`;
        let key;
        try { key = sessionStorage.getItem(storageKey); } catch { /* Storage can be unavailable in a private browser. */ }
        key ||= crypto.randomUUID();
        creationRequest.current = {source:selected.id, key};
        try { sessionStorage.setItem(storageKey,key); } catch { /* The in-memory key still protects this form. */ }
      }
      await api(url, { method: creating ? 'POST' : 'PUT', headers:creating ? {'Idempotency-Key':creationRequest.current.key} : {}, body: JSON.stringify(creating ? body : { ...body, revision: selected.revision }) });
      if (creating) { try { sessionStorage.removeItem(`fac:event-create:${selected.id}`); } catch { /* No private payload is stored. */ } }
      creationRequest.current = null;
      setSelected(null); setMode('detail'); setMessage(creating ? 'Evento creado como borrador. Puedes revisarlo y abrirlo en Eventos.' : logistical ? 'Condiciones actualizadas. Se notificó la necesidad de reconfirmar las participaciones.' : 'Borrador actualizado.');
      await load();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  return <section className="operation-space">{pending && <ConfirmationModal title={pending.title} message={pending.message} onClose={() => setPending(null)} onConfirm={() => { const run=pending.run; setPending(null); run(); }}/>}
    <div className="panel"><div className="panel-heading"><h2>Solicitudes y eventos</h2><button className="text-button" disabled={busy} onClick={() => { setSelected(null); load(); }}><RefreshCw size={15}/> Recargar</button></div><p className="section-description">La decisión y publicación corresponden al equipo. La información de contacto y la dirección exacta son privadas.</p><div className="operation-tabs"><button className={`button ${section === 'requests' ? 'primary' : 'secondary'}`} onClick={() => { setPage(1); setFilters(emptyFilters); setSection('requests'); }} disabled={busy}>Solicitudes</button><button className={`button ${section === 'events' ? 'primary' : 'secondary'}`} onClick={() => { setPage(1); setFilters(emptyFilters); setSection('events'); }} disabled={busy}>Eventos</button></div><ListFilters value={filters} states={section === 'requests' ? requestStates : eventStates} busy={busy} onApply={value => { setFilters(value); setPage(1); }}/></div>
    {error && <NotificationModal variant="error" message={error} onClose={() => setError('')}/>}{message && !error && (<NotificationModal message={message} onClose={() => setMessage('')}/>)}
    {selected ? <div className={mode === 'editor' ? 'planning-wrapper' : 'panel'}><button className="text-button" disabled={busy} onClick={() => { setSelected(null); setMode('detail'); setError(''); }}><ArrowLeft size={16}/> Volver a la lista</button>
      {mode === 'editor' ? <EventEditor key={selected.id} source={selected} editing={section === 'events'} options={options} busy={busy} onSave={saveEvent}/> : section === 'requests' ? <RequestDetail item={selected} busy={busy} onTransition={transition} onCreate={() => setMode('editor')}/> : <EventDetail item={selected} onLocationSaved={setSelected} busy={busy} onSaveInformation={saveInformation} onTransition={transition} onEdit={() => setMode('editor')}/>}
    </div> : <div className="panel">{busy && <p role="status">Actualizando registros…</p>}{data?.results.length === 0 && <div className="empty-state"><p>No hay registros que coincidan con estos filtros.</p></div>}<div className="operation-list">{data?.results.map(item => <article className="operation-item" key={item.id}><div><span className="tag">{section === 'requests' ? requestLabels[item.status] : eventLabels[item.status]}</span><h3>{section === 'requests' ? item.organization || item.contact_name : item.title}</h3><p>{item.commune} · {item.date.split('-').reverse().join('/')} · {item.start_time}–{item.end_time}</p>{section === 'requests' && <small className="help">{item.from_account ? 'Solicitud desde cuenta registrada' : item.email_verified ? 'Correo verificado' : 'Correo pendiente de verificación'}</small>}</div><button className="button secondary small" disabled={busy} onClick={() => open(item.id)}>Ver detalle</button></article>)}</div>{data && <Pagination data={data} page={page} setPage={setPage} busy={busy}/>}</div>}
  </section>;
}

function RequestDetail({ item, busy, onTransition, onCreate }) {
  const [reason, setReason] = useState('');
  return <><h2 className="detail-title">Solicitud de {item.contact_name}</h2><span className="tag">{requestLabels[item.status]}</span><dl className="detail-grid"><dt>Tipo</dt><dd>{{ person: 'Persona', company: 'Empresa', institution: 'Institución' }[item.requester_type]}</dd><dt>Organización</dt><dd>{item.organization || '—'}</dd><dt>Contacto privado</dt><dd>{item.email} · {item.phone}</dd><dt>Horario solicitado</dt><dd>{item.date} · {item.start_time}–{item.end_time} · Santiago</dd><dt>Dirección privada</dt><dd>{item.address}, {item.commune}</dd><dt>Voluntarios solicitados</dt><dd>{item.quantity}</dd><dt>Necesidad</dt><dd className="public-description">{item.description}</dd><dt>Habilidades</dt><dd>{(item.skills ?? []).map(skill => skill.name).join(', ') || 'No especificadas'}</dd><dt>Observaciones</dt><dd className="public-description">{item.observations || 'Sin observaciones'}</dd></dl>
    {!item.email_verified && !item.from_account && <div className="notice"><p>El correo no está verificado. No se puede aprobar todavía.</p></div>}
    <fieldset className="form-fieldset" disabled={busy}>
      {item.status === 'pending' && <button className="button primary" onClick={() => onTransition('in_review', '')}>Comenzar revisión</button>}
      {item.status === 'in_review' && <><label className="field">Justificación (obligatoria al rechazar)<textarea maxLength={1000} rows={3} value={reason} onChange={event => setReason(event.target.value)}/></label><div className="operation-tabs"><button className="button primary" disabled={!item.email_verified && !item.from_account} onClick={() => onTransition('approved', reason)}><Check size={17}/> Aprobar solicitud</button><button className="button secondary" disabled={!reason.trim()} onClick={() => onTransition('rejected', reason)}>Rechazar</button></div></>}
      {item.status === 'approved' && <button className="button primary" onClick={onCreate}><Plus size={17}/> Crear evento</button>}
    </fieldset>
    <h3 className="form-section-title">Eventos relacionados</h3>{(item.events ?? []).length ? <ul>{item.events.map(event => <li key={event.id}>{event.title} · {eventLabels[event.status]}</li>)}</ul> : <p className="help">Aún no se han creado eventos desde esta solicitud.</p>}
    <History rows={item.history ?? []} labels={requestLabels}/>
  </>;
}

function EventDetail({ item, busy, onTransition, onEdit, onSaveInformation, onLocationSaved }) {
  const [editingInformation, setEditingInformation] = useState(false);
  const [reason, setReason] = useState('');
  return <><h2 className="detail-title">{item.title}</h2><span className="tag">{eventLabels[item.status]}</span><p className="public-description">{item.public_description}</p><dl className="detail-grid"><dt>Fecha y horario</dt><dd>{item.date} · {item.start_time}–{item.end_time} · Santiago</dd><dt>Dirección privada</dt><dd>{item.address}, {item.commune}</dd><dt>Notas internas</dt><dd>{item.internal_notes || 'Sin notas'}</dd></dl><EventLocation event={item} onSaved={onLocationSaved}/><h3>Cupos por función</h3><ul className="position-list">{item.positions.map(position => <li key={position.id}><strong>{position.name}</strong> · {position.capacity} cupos<small>Profesiones obligatorias: {(position.required_professions || []).map(profession => profession.name).join(", ") || "Sin profesión obligatoria"}</small><small>Habilidades: {position.required_skills.map(skill => skill.name).join(', ') || 'Sin requisitos específicos'}</small><small>Documentos: {[...new Map([...position.required_documents, ...position.inherited_documents].map(document => [document.id, document])).values()].map(document => document.name).join(', ') || 'Sin requisitos adicionales'}</small></li>)}</ul>
    <fieldset className="form-fieldset" disabled={busy}>
      {item.status === 'draft' && <div className="operation-tabs"><button className="button secondary" onClick={onEdit}>Editar borrador</button><button className="button primary" onClick={() => onTransition('open', '')}>Abrir convocatoria</button></div>}
      <div className="operation-tabs">
        {item.can_edit_information && <button className="button secondary" onClick={onEdit}>Editar condiciones y solicitar reconfirmación</button>}
        {item.can_edit_information && <button className="button secondary" onClick={() => setEditingInformation(!editingInformation)}>Editar información publicada</button>}
        {item.status === 'open' && <button className="button primary" disabled={!item.ends_at || new Date(item.ends_at) > new Date()} onClick={() => onTransition('finished', '')}>Finalizar actividad</button>}
      </div>
      {item.status === 'open' && (!item.ends_at || new Date(item.ends_at) > new Date()) && <small className="help" style={{ display: 'block', marginTop: '8px' }}>Podrás finalizar la actividad cuando termine su horario.</small>}
      {['draft', 'open'].includes(item.status) && <><label className="field">Motivo de cancelación<textarea maxLength={1000} rows={2} value={reason} onChange={event => setReason(event.target.value)}/></label><button className="button secondary" disabled={!reason.trim()} onClick={() => onTransition('cancelled', reason)}>Cancelar actividad</button></>}
    </fieldset>{editingInformation && item.can_edit_information && <PublishedInformationEditor key={`${item.id}-${item.revision}`} item={item} busy={busy} onCancel={() => setEditingInformation(false)} onSave={async body => { if (await onSaveInformation(body)) setEditingInformation(false); }}/>}<section className="history-section"><h3>Cambios de información publicada</h3>{!item.changes?.length ? <p className="help">Sin cambios informativos registrados.</p> : <ol>{item.changes.map(change => <li key={change.revision}><strong>Revisión {change.revision} · {change.actor}</strong><small>{new Date(change.at).toLocaleString('es-CL', { timeZone: 'America/Santiago' })}</small><p>{change.reason}</p><small>Datos modificados: {change.fields_changed.map(field => ({ title: 'Título', public_description: 'Descripción pública', internal_notes: 'Notas internas', starts_at: 'Fecha y hora de inicio', ends_at: 'Fecha y hora de término', address: 'Dirección', commune: 'Comuna', latitude: 'Latitud', longitude: 'Longitud', is_remote: 'Modalidad', positions: 'Funciones, cupos y requisitos' }[field] || field)).join(', ')}</small></li>)}</ol>}</section><History rows={item.history} labels={eventLabels}/>
  </>;
}

function PublishedInformationEditor({ item, busy, onSave, onCancel }) {
  function submit(event) { event.preventDefault(); onSave(Object.fromEntries(new FormData(event.currentTarget))); }
  return <section className="panel published-information-editor"><h3>Actualizar información de la convocatoria</h3><p>Los horarios, la ubicación, las funciones, los cupos y los requisitos se conservan. Los cambios públicos generan avisos internos para las personas vinculadas.</p><form onSubmit={submit}><fieldset className="form-fieldset" disabled={busy}><label className="field">Título público<input name="title" defaultValue={item.title} maxLength={150} required/></label><label className="field">Descripción pública<textarea name="public_description" defaultValue={item.public_description} minLength={20} maxLength={2000} required rows={4}/></label><p className="help">Evita datos de contacto e información sensible de las personas beneficiarias.</p><label className="field">Notas internas<textarea name="internal_notes" defaultValue={item.internal_notes} maxLength={1500} rows={3}/></label><label className="field">Motivo del cambio<textarea name="reason" minLength={8} maxLength={1000} rows={2} required/></label><div className="actions"><button className="button primary" disabled={busy}>{busy ? 'Guardando…' : 'Guardar cambios y comunicar'}</button><button type="button" className="button secondary" disabled={busy} onClick={onCancel}>Cancelar edición</button></div></fieldset></form></section>;
}

function History({ rows, labels }) {
  return <section className="history-section"><h3>Historial de estados</h3>{rows.length === 0 ? <p className="help">Sin cambios de estado.</p> : <ol>{rows.map((row, index) => <li key={index}><strong>{labels[row.from]} → {labels[row.to]}</strong><small>{new Date(row.at).toLocaleString('es-CL', { timeZone: 'America/Santiago' })}</small>{row.reason && <p>{row.reason}</p>}</li>)}</ol>}</section>;
}

export function EventEditor({ source, editing, options, busy, onSave }) {
  const [validationError, setValidationError] = useState('');
  const logistical = editing && source.status === "open";
  const [location, setLocation] = useState(source.location || { latitude:null, longitude:null, is_remote:false });
  const [preview, setPreview] = useState({ title: editing ? source.title : '', date: source.date, start_time: source.start_time, end_time: source.end_time, commune: source.commune });
  const [positions, setPositions] = useState(() => editing
    ? source.positions.map(position => ({ ...(logistical ? { id:position.id } : {}), required_professions:(position.required_professions || []).map(item => item.id), name: position.name, capacity: position.capacity, required_skills: position.required_skills.map(item => item.id), required_documents: position.required_documents.map(item => item.id), desired_skills:(position.desired_skills || []).map(item => item.id) }))
    : [{ name: 'Apoyo general', capacity: source.quantity, required_skills: source.skills.filter(skill => options.skills.some(option => option.id === skill.id)).map(skill => skill.id), required_professions:[], required_documents: [], desired_skills:[] }]);
  function change(index, field, value) { setPositions(current => current.map((position, at) => at === index ? { ...position, [field]: value } : position)); }
  function toggle(index, field, id) { const current = positions[index][field] || []; change(index, field, current.includes(id) ? current.filter(value => value !== id) : [...current, id]); }
  function submit(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    onSave({ ...values, ...location, ...(location.is_remote ? { address:'Actividad remota', commune:'En línea' } : {}), positions });
  }
  return <form onInvalidCapture={event => showValidation(event,setValidationError)} className="planning-form" onChange={event => setPreview(Object.fromEntries(new FormData(event.currentTarget)))} onSubmit={submit}><fieldset className="form-fieldset" disabled={busy}>
    {validationError && <NotificationModal variant="error" message={validationError} onClose={() => setValidationError('')}/>}<div className="panel"><span className="eyebrow">PLANIFICACIÓN DE VOLUNTARIADO</span><h2 className="detail-title">{logistical ? 'Editar condiciones de la convocatoria' : editing ? 'Editar borrador de convocatoria' : 'Nueva planificación y convocatoria'}</h2><p>Configura el horario, las funciones y los requisitos antes de publicar.</p></div>
    {logistical && <section className="panel notice"><p>Al cambiar horario, ubicación, funciones, cupos o requisitos se liberan los cupos confirmados. Los titulares y respaldos deben aceptar nuevamente en 48 horas o antes del inicio. Se verifican otra vez requisitos, disponibilidad y cupos. Las funciones existentes conservan su historial.</p><label className="field">Motivo del cambio<textarea name="reason" minLength={8} maxLength={1000} required rows={2}/></label></section>}
    <div className="request-stepper planning-stepper">{['Información', 'Funciones y cupos', 'Requisitos', 'Coordinación'].map((label, index) => <span key={label}><b>{index + 1}</b>{label}</span>)}</div>
    <div className="planning-layout"><div className="planning-content"><section className="panel"><h3><span>1</span> Información general de la actividad</h3>
    <label className="field">Título público<input name="title" defaultValue={editing ? source.title : ''} maxLength={150} required/></label>
    <label className="field">Descripción pública revisada<textarea name="public_description" defaultValue={editing ? source.public_description : ''} minLength={20} maxLength={2000} rows={4} required/></label><p className="help">No copies datos de contacto, dirección exacta ni información sensible de beneficiarios.</p>
    <div className="form-row"><label className="field">Fecha<input name="date" type="date" defaultValue={source.date} required/></label><label className="field">Comuna<input name="commune" defaultValue={source.commune} maxLength={80} required={!location.is_remote}/></label></div>
    <div className="form-row"><label className="field">Inicio<input name="start_time" type="time" step={60} defaultValue={source.start_time} required/></label><label className="field">Término<input name="end_time" type="time" step={60} defaultValue={source.end_time} required/></label></div><p className="help">Hora de Santiago. Inicio y término dentro del mismo día.</p>
    <label className="field">Dirección privada<input name="address" defaultValue={source.address} maxLength={250} required={!location.is_remote}/></label><label className="checkbox"><input type="checkbox" checked={location.is_remote} onChange={e => setLocation({ latitude:null, longitude:null, is_remote:e.target.checked })}/>Actividad remota</label>{!location.is_remote && <LocationPicker value={location} onChange={setLocation}/>}
    <label className="field">Notas internas<textarea name="internal_notes" defaultValue={editing ? source.internal_notes : ''} maxLength={1500} rows={2}/></label>
    </section><section className="panel"><h3 className="form-section-title"><span>2</span> Funciones, cupos y requisitos</h3><p className="help">Hasta 20 funciones y 500 cupos en total. Los requisitos documentales de las habilidades también se considerarán al evaluar a los candidatos.</p>
    {positions.map((position, index) => <section className="position-editor" key={index}><div className="form-row"><label className="field">Nombre de la función<input required value={position.name} maxLength={100} onChange={event => change(index, 'name', event.target.value)}/></label><label className="field">Cupos<input required type="number" min={1} max={500} value={position.capacity} onChange={event => change(index, 'capacity', event.target.value === '' ? '' : Number(event.target.value))}/></label></div>
      <fieldset className="catalog-section"><legend>Profesiones obligatorias (debe cumplir todas y acreditar sus documentos)</legend><Choices options={options.professions || []} selected={position.required_professions || []} onToggle={id => toggle(index, "required_professions", id)}/></fieldset>
      <fieldset className="catalog-section"><legend>Habilidades obligatorias</legend><Choices options={options.skills} selected={position.required_skills} onToggle={id => toggle(index, 'required_skills', id)}/></fieldset>
      <fieldset className="catalog-section"><legend>Habilidades deseables (puntúan, no excluyen)</legend><Choices options={options.skills} selected={position.desired_skills || []} onToggle={id => toggle(index, 'desired_skills', id)}/></fieldset><fieldset className="catalog-section"><legend>Documentos adicionales</legend><Choices options={options.documents} selected={position.required_documents} onToggle={id => toggle(index, 'required_documents', id)}/></fieldset>
      <button className="text-button" type="button" disabled={positions.length <= 1 || Boolean(position.id)} onClick={() => setPositions(current => current.filter((_, at) => at !== index))}><Trash2 size={15}/> Quitar función</button>
    </section>)}
    <button className="button secondary" type="button" disabled={positions.length >= 20} onClick={() => setPositions(current => [...current, { name: '', capacity: 1, required_skills: [], required_professions:[], required_documents: [], desired_skills: [] }])}><Plus size={16}/> Agregar función</button>
    </section><section className="panel"><h3><span>3</span> Coordinación de la convocatoria</h3><p>Al abrir la convocatoria, los voluntarios podrán postular desde su espacio. La coordinación revisa los candidatos y confirma los cupos.</p><div className="notice"><ShieldCheck size={20}/><p>Las invitaciones vencen en 48 horas o al inicio de la actividad. El contacto por WhatsApp es manual y requiere autorización del voluntario.</p></div></section></div><aside className="planning-side"><section className="panel"><h3><MessageSquare size={19}/> Vista previa de convocatoria</h3><span className="tag">Información para el voluntario</span><div className="phone-preview"><div className="phone-header"><strong>Fundación Apoyo Comunitario</strong></div><div className="phone-conversation"><div className="message-bubble"><span className="eyebrow">NUEVA OPORTUNIDAD</span><h3>{preview.title || 'Título de la actividad'}</h3><p><ScheduleIcon size={14}/>{preview.date || 'Fecha por definir'} · {preview.start_time}–{preview.end_time}</p><p><MapPin size={14}/>{preview.commune || 'Comuna por definir'}</p><p>Revisa los requisitos y confirma tu disponibilidad desde tu espacio.</p></div></div></div></section><section className="panel"><h3>Resumen de la convocatoria</h3><div className="planning-summary-row"><span>Funciones</span><strong>{positions.length}</strong></div><div className="planning-summary-row"><span>Cupos definidos</span><strong>{positions.reduce((total, item) => total + Number(item.capacity || 0), 0)}</strong></div><div className="planning-summary-row"><span>Estado al guardar</span><strong>{logistical ? "Abierta: requiere reconfirmación" : "Borrador"}</strong></div><p className="help">La publicación y el envío de invitaciones son acciones posteriores del equipo.</p></section></aside></div>
    <div className="form-actions"><span className="help">Total: {positions.reduce((total, item) => total + Number(item.capacity || 0), 0)} cupos.</span><button className="button primary" disabled={busy}>{busy ? 'Guardando…' : logistical ? 'Guardar condiciones y comunicar' : 'Guardar borrador'}</button></div>
  </fieldset></form>;
}

function Choices({ options, selected, onToggle }) {
  const unavailable = selected.filter(id => !options.some(option => option.id === id));
  return <div className="request-skills">{options.map(option => <label key={option.id} className="checkbox"><input type="checkbox" checked={selected.includes(option.id)} onChange={() => onToggle(option.id)}/>{option.name}</label>)}{unavailable.map(id => <label className="checkbox" key={id}><input type="checkbox" checked onChange={() => onToggle(id)}/>Requisito desactivado #{id}: quítalo antes de guardar.</label>)}{options.length === 0 && unavailable.length === 0 && <p className="help">No hay opciones activas.</p>}</div>;
}
