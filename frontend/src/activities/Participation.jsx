import Pagination from '../components/Pagination';
import { useEffect, useRef, useState } from 'react';
import { api, readSnapshot } from '../api';
import { CalendarDays, Check, MapPin, MessageSquare, ShieldCheck, Users } from 'lucide-react';
import { Avatar } from '../design/Overview';
import CandidateMap, { CandidateScore } from './CandidateMap';
import Contacts, { ContactCandidateButton } from './Contacts';
import { EventLocation } from '../maps/LocationSettings';
import ListFilters from './ListFilters';
import { emptyFilters, eventStates, operationPath } from './list-filters';
import NotificationModal from '../components/NotificationModal';
import ConfirmationModal from '../components/ConfirmationModal';


export const participationLabels = { applied: 'Postulación pendiente', invited: 'Invitación pendiente', confirmed: 'Confirmado', waitlisted: 'Lista de espera', declined: 'Invitación rechazada', cancelled: 'Cancelado', rejected: 'No seleccionado', expired: 'Invitación vencida' };
export const participationTitle = item => `${item.assignment === 'backup' ? 'Respaldo' : 'Titular'} · ${participationLabels[item.status] || item.status}`;
const formatDate = value => new Date(value).toLocaleString('es-CL', { timeZone: 'America/Santiago' });

export function MyParticipations() {
  const [participationStatus, setParticipationStatus] = useState(null);
  const [withdrawItem, setWithdrawItem] = useState(null);
  const [data, setData] = useState(() => readSnapshot('activities/participations/?page=1')), [page, setPage] = useState(1), [error, setError] = useState(''), [busy, setBusy] = useState(false);
  async function load() { setError(''); try { const [items, status] = await Promise.all([api(`activities/participations/?page=${page}`), api('activities/participation-status/')]); setData(items); setParticipationStatus(status); } catch (err) { setError(err.message); } }
  useEffect(() => { setData(readSnapshot(`activities/participations/?page=${page}`)); load(); }, [page]);
  async function decide(item, action) {
    setBusy(true); setError('');
    try { await api(`activities/participations/${item.id}/decision/`, { method: 'POST', body: JSON.stringify({ revision: item.revision, action }) }); await load(); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  return <section className="panel">{withdrawItem && (
      <ConfirmationModal
        title="¿Retirar participación?"
        message="¿Confirmas retirar tu participación de esta actividad?, Si la retiras no podrás volver a postular ni aceptar invitaciones para esta actividad. El cambio quedará registrado."
        onClose={() => setWithdrawItem(null)}
        onConfirm={() => {
          const item = withdrawItem;
          setWithdrawItem(null);
          decide(item, 'withdraw');
        }}
      />
    )}
    <RestrictionNotice status={participationStatus}/><div className="panel-heading"><h2>Mis participaciones e invitaciones</h2><button className="button secondary" onClick={load} disabled={busy}>Actualizar</button></div><p>Las invitaciones vencen en 48 horas o al inicio del evento. Los cupos se asignan al confirmar; si se completan, pasarás a lista de espera.</p>{error && <NotificationModal variant="error" message={error} onClose={() => setError('')}/>}{!data && !error && <p role="status">Cargando participaciones…</p>}{data?.results.length === 0 && <p>Aún no tienes postulaciones o invitaciones. Revisa las oportunidades abiertas.</p>}{data?.results.map(item => <article className="panel" key={item.id}><span className="pill">{participationTitle(item)}</span><h3>{item.title}</h3>{item.requires_reconfirmation && item.status === "invited" && <p className="notice">Cambiaron las condiciones de esta actividad. Revisa el horario y los requisitos actuales antes de aceptar nuevamente. Tu cupo anterior no está reservado.</p>}<p className="public-description">{item.public_description}</p>{item.assignment === 'backup' && <p className="help">Aceptar como respaldo no asigna un cupo titular. Si te activan, recibirás una nueva invitación para confirmar.</p>}<p>{item.position} · {formatDate(item.starts_at)} · {item.commune}</p>{item.current_requirements && <div className="notice"><div><strong>Requisitos actuales de la función</strong><p>Profesiones: {item.current_requirements.required_professions.map(entry => entry.name).join(", ") || "Sin profesión obligatoria"}</p><p>Habilidades: {item.current_requirements.required_skills.map(entry => entry.name).join(", ") || "Sin habilidades obligatorias"}</p><p>Documentos: {[...new Map([...item.current_requirements.required_documents, ...item.current_requirements.inherited_documents].map(entry => [entry.id, entry])).values()].map(entry => entry.name).join(", ") || "Sin documentos adicionales"}</p></div></div>}{item.address && <p>Dirección: {item.address}</p>}{item.event_status === 'cancelled' && <p className="notice">El evento fue cancelado.</p>}{item.expires_at && item.status === 'invited' && <p>Responde antes de {formatDate(item.expires_at)}</p>}{item.attendance && <p>Asistencia: {item.attendance === 'present' ? 'Presente' : 'Ausente'}</p>}{item.event_status === 'open' && new Date(item.starts_at) > new Date() && <div className="actions">{item.status === 'invited' && <><button className="button primary" disabled={busy} onClick={() => decide(item, 'accept')}>{item.assignment === 'backup' ? 'Aceptar como respaldo' : 'Aceptar como titular'}</button><button className="button secondary" disabled={busy} onClick={() => decide(item, 'decline')}>Rechazar</button></>}{['applied', 'confirmed', 'waitlisted'].includes(item.status) && <button className="button secondary" disabled={busy} onClick={() => setWithdrawItem(item)}>Retirar participación</button>}</div>}</article>)}<Pagination data={data} page={page} setPage={setPage}/></section>;
}

export function RestrictionNotice({ status }) {
  if (!status?.restricted) return null;
  return <section className="notice" role="status"><ShieldCheck size={22}/><div><strong>Tu participación tiene una restricción vigente</strong><p>{status.reason}</p><p>{status.expires_at ? `Vigente hasta el ${new Date(status.expires_at).toLocaleDateString('es-CL', { timeZone: 'America/Santiago' })}, al finalizar el día en Santiago.` : 'El equipo debe retirar esta restricción para habilitar nuevas participaciones.'}</p><p>Mientras esté vigente, no puedes postular ni confirmar nuevos cupos.</p></div></section>;
}

export { default as Notifications } from './Notifications';

export default function Participants({ mode = 'participants', initialEventId = null, onEventChange }) {
  const candidateRequest = useRef(0);
  const candidateAbort = useRef(null);
  const participantRequest = useRef(0), participantAbort = useRef(null);
  const [pendingDecision, setPendingDecision] = useState(null);
  const [eventFilters, setEventFilters] = useState(emptyFilters);
  const [candidatesLoading, setCandidatesLoading] = useState(false);
  const [eligibleOnly, setEligibleOnly] = useState(true), [previewName, setPreviewName] = useState('');
  const [selectedCandidate, setSelectedCandidate] = useState(null), [contactVersion, setContactVersion] = useState(0);
  const [backups, setBackups] = useState(null), [backupPage, setBackupPage] = useState(1);
  const [events, setEvents] = useState(() => readSnapshot('activities/operations/events/?compact=1&page=1')), [event, setEvent] = useState(null), [position, setPosition] = useState('');
  const [participants, setParticipants] = useState(null), [candidates, setCandidates] = useState(null), [page, setPage] = useState(1), [candidatePage, setCandidatePage] = useState(1);
  const [eventPage, setEventPage] = useState(1), [error, setError] = useState(''), [message, setMessage] = useState(''), [busy, setBusy] = useState(false);
  useEffect(() => { let active=true; setError(''); const path=operationPath('events',eventPage,eventFilters); setEvents(readSnapshot(path)); api(path).then(result => { if(active) setEvents(result); }).catch(err => { if(active) setError(err.message); }); return () => { active=false; }; }, [eventPage,eventFilters]);
  async function open(id) {
    if (onEventChange && id !== initialEventId) { onEventChange(id); return; }
    setBusy(true); setError('');
    try { const result = await api(`activities/operations/events/${id}/`); setEvent(result); setPosition(String(result.positions[0]?.id || '')); setPage(1); setCandidatePage(1); setBackupPage(1); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  useEffect(() => { if (initialEventId) open(initialEventId); }, [initialEventId]);
  async function load() {
    if (!event) return;
    const version = ++participantRequest.current;
    participantAbort.current?.abort();
    const controller = new AbortController(); participantAbort.current = controller;
    setError('');
    try { const [main, reserve] = await Promise.all([api(`activities/operations/events/${event.id}/participants/?page=${page}${mode === 'participants' ? '&assignment=primary' : '&compact=1'}`, {signal:controller.signal}), mode === 'participants' ? api(`activities/operations/events/${event.id}/participants/?page=${backupPage}&assignment=backup`, {signal:controller.signal}) : Promise.resolve(null)]); if (version === participantRequest.current) { setParticipants(main); setBackups(reserve); } }
    catch (err) { if (err.name !== 'AbortError' && version === participantRequest.current) setError(err.message); }
  }
  const matchingClosed = event && (['finished', 'cancelled'].includes(event.status) || new Date(event.ends_at) <= new Date());
  async function loadCandidates() {
    if (mode !== 'matching' || !event || !position || matchingClosed) return;
    const requestId = ++candidateRequest.current;
    candidateAbort.current?.abort();
    const controller = new AbortController();
    candidateAbort.current = controller;
    const path = `activities/operations/events/${event.id}/positions/${position}/candidates/?page=${candidatePage}&eligible_only=${eligibleOnly ? '1' : '0'}`;
    const snapshot = readSnapshot(path);
    setCandidates(snapshot);
    setCandidatesLoading(true);
    try { const data = await api(path, {signal:controller.signal}); if (requestId === candidateRequest.current) setCandidates(data); }
    catch (err) { if (err.name !== 'AbortError' && requestId === candidateRequest.current) setError(err.message); }
    finally { if (requestId === candidateRequest.current) setCandidatesLoading(false); }
  }
  useEffect(() => { setParticipants(null); load(); return () => { participantRequest.current++; participantAbort.current?.abort(); }; }, [event?.id, page, backupPage]);
  useEffect(() => { setCandidates(null); setSelectedCandidate(null); }, [event?.id, position, candidatePage, eligibleOnly]);
  useEffect(() => { loadCandidates(); return () => { candidateRequest.current++; candidateAbort.current?.abort(); }; }, [event?.id, event?.revision, event?.status, event?.ends_at, position, candidatePage, mode, eligibleOnly]);
  async function invite(profileId, assignment = 'primary', positionId = position, confirmed = false) {
    if (!confirmed) { setError(''); setMessage(''); setPendingDecision({profileId, assignment, positionId, action:'invite'}); return; }
    setBusy(true); setError(''); setMessage('');
    try { await api(`activities/operations/events/${event.id}/participants/`, { method: 'POST', body: JSON.stringify({ profile_id: profileId, position_id: Number(positionId), assignment }) }); setMessage(`Invitación como ${assignment === 'backup' ? 'respaldo' : 'titular'} creada. La persona puede responder desde su cuenta.`); await load(); await loadCandidates(); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  async function decide(item, action, confirmed = false) {
    if (['cancel', 'reject', 'confirm', 'invite-backup', 'activate-backup'].includes(action) && !confirmed) {
  setError(''); setMessage(''); setPendingDecision({ item, action });
  return;
  }
    setBusy(true); setError(''); setMessage('');
    try { const result = await api(`activities/participations/${item.id}/decision/`, { method: 'POST', body: JSON.stringify({ revision: item.revision, action }) }); setMessage(['invite-backup', 'activate-backup'].includes(action) ? 'Invitación creada. La persona debe aceptarla desde su cuenta.' : `Participación actualizada: ${participationTitle(result)}.`); await load(); await loadCandidates(); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  const matching = mode === 'matching';
  function actions(item) {
    return <div className="participant-actions">{event.status === 'open' && new Date(item.starts_at) > new Date() && <>{['applied', 'waitlisted'].includes(item.status) && <><button className="button primary small" disabled={busy || !item.eligible} onClick={() => decide(item, 'confirm')}>Confirmar cupo</button><button className="button secondary small" disabled={busy || !item.eligible} onClick={() => decide(item, 'invite-backup')}>Proponer como respaldo</button><button className="text-button danger-text" disabled={busy} onClick={() => decide(item, 'reject')}>No seleccionar</button></>}{item.assignment === 'backup' && ['declined', 'cancelled', 'rejected', 'expired'].includes(item.status) && <button className="button secondary small" disabled={busy || !item.eligible} onClick={() => invite(item.profile_id, 'backup', item.position_id)}>Volver a invitar como respaldo</button>}{item.assignment === 'backup' && item.status === 'confirmed' && <button className="button primary small" disabled={busy || !item.eligible || !participants?.stats?.vacancies?.some(row => row.position_id === item.position_id)} onClick={() => decide(item, 'activate-backup')}>Activar respaldo: enviar invitación</button>}{['applied', 'invited', 'confirmed', 'waitlisted'].includes(item.status) && <button className="text-button danger-text" disabled={busy} onClick={() => decide(item, 'cancel')}>Cancelar</button>}{item.status === 'invited' && item.whatsapp_url && <ContactCandidateButton eventId={event.id} positionId={item.position_id} profileId={item.profile_id} disabled={!item.eligible} onChanged={() => setContactVersion(value => value+1)}/>}</>}{['open', 'finished'].includes(event.status) && item.status === 'confirmed' && item.assignment !== 'backup' && new Date(item.starts_at) <= new Date() && <><button className="button secondary small" disabled={busy} onClick={() => decide(item, 'present')}>Presente</button><button className="button secondary small" disabled={busy} onClick={() => decide(item, 'absent')}>Ausente</button></>}</div>;
  }
  return <section className="coordination-page">
  {pendingDecision && (
    <ConfirmationModal
      title={pendingDecision.action === 'invite' ? `¿Invitar como ${pendingDecision.assignment === 'backup' ? 'respaldo' : 'titular'}?` : ({confirm:'¿Confirmar cupo?', 'invite-backup':'¿Proponer como respaldo?', 'activate-backup':'¿Invitar como titular?', cancel:'¿Cancelar participación?', reject:'¿No seleccionar esta participación?'})[pendingDecision.action]}
      message={['invite','invite-backup','activate-backup'].includes(pendingDecision.action) ? 'Se creará una invitación. La persona debe aceptarla; esta acción no confirma un cupo ni envía un mensaje por WhatsApp.' : 'Se registrará esta decisión y se verificarán los requisitos y cupos correspondientes.'}
      onClose={() => setPendingDecision(null)}
      onConfirm={() => {
        const { item, action, profileId, assignment, positionId } = pendingDecision;
        setPendingDecision(null);
        if (action === 'invite') invite(profileId, assignment, positionId, true);
        else decide(item, action, true);
      }}
    />
  )}
  {error && <NotificationModal variant="error" message={error} onClose={() => setError('')}/>}{message && !error && (<NotificationModal message={message} onClose={() => setMessage('')}/>)}{!event ? <><section className="panel"><h2>{matching ? 'Selecciona una convocatoria' : 'Gestiona tus eventos y participantes'}</h2><p>{matching ? 'Compara habilidades, documentos y disponibilidad para encontrar candidatos.' : 'Revisa la dotación, las postulaciones y la asistencia de cada actividad.'}</p><ListFilters value={eventFilters} states={eventStates} busy={busy} onApply={value => { setEventFilters(value); setEventPage(1); }}/></section>{!events && !error && <p role="status">Cargando eventos…</p>}{events?.results.length === 0 && <p className="panel empty-state">No hay convocatorias que coincidan con estos filtros.</p>}<div className="event-selector-grid">{events?.results.map(item => <article className="panel event-selection" key={item.id}><span className="tile-icon"><CalendarDays size={24}/></span><span className="tag">{{ draft: 'Borrador', open: 'Convocatoria abierta', finished: 'Finalizado', cancelled: 'Cancelado' }[item.status]}</span><h3>{item.title}</h3><p><CalendarDays size={14}/>{item.date} · {item.start_time}–{item.end_time}</p><p><MapPin size={14}/>{item.commune}</p><button className="button primary" disabled={busy || (matching && (['finished', 'cancelled'].includes(item.status) || new Date(item.ends_at) <= new Date()))} onClick={() => open(item.id)}>{matching ? 'Encontrar candidatos' : 'Administrar participantes'}</button></article>)}</div>{events?.results.length === 0 && <div className="panel empty-state"><CalendarDays size={32}/><h3>Todavía no hay eventos</h3><p>Primero revisa una solicitud aprobada y planifica su convocatoria.</p></div>}<Pagination data={events} page={eventPage} setPage={setEventPage}/></> : <>
    <section className="panel event-command"><span className="event-command-icon"><Users size={32}/></span><div><span className="eyebrow">{matching ? 'MATCHING Y CONVOCATORIA' : 'GESTIÓN DE EVENTO'}</span><h2>{event.title}</h2><p><CalendarDays size={16}/>{event.date} · {event.start_time}–{event.end_time}<MapPin size={16}/>{event.commune}</p></div><button className="button secondary small" onClick={() => { setEvent(null); setError(''); setMessage(''); onEventChange?.(null); }}>Cambiar evento</button></section>
    <details className="panel"><summary>Consultar o actualizar ubicación de la convocatoria</summary><EventLocation event={event} onSaved={setEvent}/></details><div className="stitch-metrics compact-metrics">{[[participants?.stats?.capacity || 0, 'Cupos definidos'], [participants?.stats?.confirmed || 0, 'Titulares confirmados'], [participants?.stats?.backups || 0, 'Respaldos aceptados'], [participants?.stats?.waiting || 0, 'En lista de espera'], [participants?.stats?.invited || 0, 'Invitaciones vigentes']].map(([value, label]) => <article className="metric-card" key={label}><span className="metric-name">{label}</span><strong>{value}</strong></article>)}</div>
    {event.status === 'open' && participants?.stats?.vacancies?.length > 0 && <section className="panel vacancy-summary"><div><h3>Cupos titulares disponibles</h3><p>{participants.stats.vacancies.map(item => `${item.name}: ${item.available}`).join(' · ')}</p><small>La coordinación elige a qué respaldo activar. El cupo se confirma cuando la persona acepta la invitación.</small></div><button className="button secondary small" disabled={busy} onClick={() => { load(); loadCandidates(); }}>Actualizar dotación</button></section>}
    {matching ? matchingClosed ? <section className="panel"><h2>Convocatoria cerrada</h2><p>No se pueden buscar candidatos para una actividad finalizada o cancelada. Puedes consultar su historial desde Solicitudes y eventos.</p></section> : <><section className="panel matching-filters"><h2><ShieldCheck size={22}/> Requisitos y afinidad de candidatos</h2><div className="matching-filter-grid"><label className="field">Función<select value={position} onChange={e => { setPosition(e.target.value); setCandidatePage(1); }}>{event.positions.map(item => <option key={item.id} value={item.id}>{item.name} · {item.capacity} cupos</option>)}</select></label><div className="filter-explainer"><strong>Profesiones, habilidades y documentos</strong><small>Se exigen todas las profesiones obligatorias y sus títulos vigentes para la fecha del evento.</small></div><div className="filter-explainer"><strong>Disponibilidad y proximidad</strong><small>Horario compatible y distancia aproximada en línea recta.</small></div><label className="checkbox filter-explainer"><input type="checkbox" checked={eligibleOnly} onChange={e => { setEligibleOnly(e.target.checked); setCandidatePage(1); }}/>Mostrar solo candidatos elegibles</label></div></section>{candidatesLoading && <p role="status">Actualizando candidatos…</p>}<CandidateMap eligibleOnly={eligibleOnly} data={candidates} selected={selectedCandidate} onSelect={id => { setSelectedCandidate(id); setPreviewName(candidates?.results.find(row => row.id === id)?.name || ''); }}/><div className="stitch-columns matching-columns"><section className="stack"><div className="section-heading-inline"><h2>Candidatos para tu convocatoria</h2><span className="tag">{candidatesLoading && !candidates ? 'Calculando…' : `${candidates?.total || 0} perfiles`}</span></div>{candidates?.results.filter(item => !eligibleOnly || item.eligible).map(item => <article className={`panel candidate-card ${item.eligible ? 'eligible' : ''} ${selectedCandidate === item.id ? 'selected' : ''}`} key={item.id} onClick={() => { setSelectedCandidate(item.id); setPreviewName(item.name); }}><div className="candidate-heading"><Avatar name={item.name} large/><div><h3>{item.name || 'Voluntario'}</h3><p><MapPin size={14}/>{item.commune || 'Sin comuna'}{item.nearby && ' · Misma comuna'}</p></div><span className={`candidate-result ${item.eligible ? 'eligible' : ''}`}>{item.eligible ? 'Cumple requisitos' : 'Por revisar'}</span></div><CandidateScore item={item}/><div className="candidate-breakdown"><span className="eyebrow">COMPATIBILIDAD PARA ESTA FUNCIÓN</span>{item.eligible ? <><p><Check size={16}/> Habilidades y documentación vigentes</p><p><Check size={16}/> Disponibilidad compatible, sin cruces confirmados</p></> : item.reasons.map(reason => <p key={reason}><ShieldCheck size={16}/>{reason}</p>)}</div><div className="actions"><button className="button secondary small" onClick={() => setPreviewName(item.name)}>Vista previa del mensaje</button><button className="button primary small" disabled={busy || !item.eligible || item.already_registered} onClick={() => invite(item.id)}><MessageSquare size={15}/>{item.already_registered ? 'Participación registrada' : 'Invitar como titular'}</button><button className="button secondary small" disabled={busy || !item.eligible || item.already_registered} onClick={() => invite(item.id, 'backup')}>Invitar como respaldo</button><ContactCandidateButton eventId={event.id} positionId={position} profileId={item.id} contact={item.contact} disabled={!item.eligible || !item.contact_allowed} onChanged={() => setContactVersion(value => value+1)}/></div></article>)}{candidates?.results.filter(item => !eligibleOnly || item.eligible).length === 0 && <div className="panel empty-state"><p>No hay candidatos con estos criterios en esta página.</p></div>}<Pagination data={candidates} page={candidatePage} setPage={setCandidatePage}/></section><aside className="stack"><section className="panel"><h2><MessageSquare size={23}/> Vista previa de invitación</h2><span className="tag">Contacto asistido por el equipo</span><div className="phone-preview"><div className="phone-header"><Avatar name="Apoyo Comunitario"/><div><strong>Apoyo Comunitario</strong><small>Coordinación de voluntariado</small></div></div><div className="phone-conversation"><div className="message-bubble"><span className="eyebrow">INVITACIÓN A PARTICIPAR</span><p>Hola{previewName ? `, ${previewName}` : ''}. Tenemos una oportunidad de voluntariado para ti.</p><h3>{event.title}</h3><p><CalendarDays size={15}/>{event.date} · {event.start_time}–{event.end_time}</p><p><MapPin size={15}/>{event.commune}</p><p>Revisa la invitación y confirma tu disponibilidad desde tu cuenta.</p><span className="message-preview-action">Aceptar o rechazar desde Mi espacio</span></div></div></div><p className="help">Crear la invitación genera una notificación en la web. WhatsApp se prepara manualmente cuando el voluntario autorizó ese contacto.</p></section><section className="panel"><h2>Estado de las invitaciones</h2>{participants?.results.filter(item => ['invited', 'confirmed', 'declined', 'expired'].includes(item.status)).map(item => <div className="invitation-status-row" key={item.id}><strong>{item.name}</strong><span className="tag">{participationTitle(item)}</span>{item.whatsapp_url && item.status === 'invited' && <ContactCandidateButton eventId={event.id} positionId={item.position_id} profileId={item.profile_id} onChanged={() => setContactVersion(value => value+1)}/>}</div>)}<p className="help">Las invitaciones vencen en 48 horas o al inicio de la actividad. La lista de espera se coordina manualmente.</p></section></aside></div></> : <div className="stitch-columns participant-columns"><section className="panel"><div className="panel-heading"><h2><Users size={22}/> Registro de participantes</h2><span className="tag">{participants?.total || 0} registros</span></div><p>Funciones asignadas, confirmaciones y control de asistencia.</p><div className="table-scroll"><table className="stitch-table participants-table"><thead><tr><th>Voluntario</th><th>Función</th><th>Estado</th><th>Coordinación</th></tr></thead><tbody>{participants?.results.map(item => <tr key={item.id}><td><span className="table-person"><Avatar name={item.name}/><span><strong>{item.name || item.email}</strong><small>{item.email}</small></span></span></td><td>{item.position}</td><td><span className={`document-status ${item.status === 'confirmed' ? 'validated' : 'pending'}`}>{participationTitle(item)}</span>{item.attendance && <small>{item.attendance === 'present' ? 'Presente' : 'Ausente'}</small>}</td><td>{actions(item)}</td></tr>)}</tbody></table></div>{participants?.results.length === 0 && <div className="empty-state"><p>Aún no hay postulaciones ni invitaciones para esta actividad.</p></div>}<Pagination data={participants} page={page} setPage={setPage}/></section><aside className="stack"><section className="panel"><div className="panel-heading"><h2><ShieldCheck size={22}/> Respaldos disponibles</h2><span className="tag">{participants?.stats?.backups || 0} aceptados</span></div><p>Invitaciones y respaldos de este evento. Una persona debe aceptar ser respaldo antes de que puedas activarla y pedir su confirmación como titular.</p>{backups?.results.map(item => <article className="waiting-card" key={item.id}><span className="tag">{participationTitle(item)}</span><div className="table-person"><Avatar name={item.name}/><h3>{item.name}</h3></div><p>{item.position}</p>{!item.eligible && <p className="help">Requisitos o disponibilidad por revisar: no se puede activar ahora.</p>}{actions(item)}</article>)}{backups?.total === 0 && <div className="empty-state"><p>No hay respaldos registrados para este evento.</p></div>}<Pagination data={backups} page={backupPage} setPage={setBackupPage}/></section><section className="panel"><h2><ShieldCheck size={22}/> Lista de espera</h2><p>Confirma un cupo cuando esté disponible. Se vuelven a revisar los requisitos antes de asignarlo.</p>{participants?.results.filter(item => item.status === 'waitlisted').map((item, index) => <article className="waiting-card" key={item.id}><span className="tag">En espera</span><div className="table-person"><Avatar name={item.name}/><h3>{item.name}</h3></div><p>{item.position}</p>{actions(item)}</article>)}{participants?.stats?.waiting === 0 && <div className="empty-state"><p>No hay personas en espera.</p></div>}<p className="help">Se muestran las personas de la página actual del registro.</p></section></aside></div>}
    <Contacts eventId={event.id} refreshKey={contactVersion} onChanged={() => { load(); loadCandidates(); }}/></>}</section>;
}

export { default as Pagination } from '../components/Pagination';
