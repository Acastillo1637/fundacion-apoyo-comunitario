import NotificationModal from '../components/NotificationModal';
import { useEffect, useState } from 'react';
import { ArrowRight, Award, CalendarDays, FileCheck2, MapPin, ShieldCheck } from 'lucide-react';
import { api, readSnapshot } from '../api';
import Availability from '../volunteers/Availability';
import { participationTitle, RestrictionNotice } from '../activities/Participation';
import { Avatar } from './Overview';

const statuses = { pending: 'Pendiente de revisión', validated: 'Validado', rejected: 'Observado', expired: 'Vencido' };

export default function VolunteerHome({ user, navigate }) {
  const [data, setData] = useState(() => readSnapshot('volunteer-overview/')), [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    api('volunteer-overview/').then(result => { if (active) setData(result); })
      .catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, []);
  const name = `${user.first_name} ${user.last_name}`;
  const latest = [...new Map(data?.documents.documents.map(item => [item.document_type, item]).reverse() || []).values()];
  return <div className="volunteer-home"><section className="panel volunteer-identity"><Avatar name={name} large/><div className="volunteer-identity-copy"><span className="eyebrow">PORTAL DEL VOLUNTARIO</span><h1>{name}</h1><p>{data?.qualifications.professions.map(item => item.name).join(' · ') || 'Un lugar para compartir tu tiempo y tus habilidades.'}</p><span className="event-meta"><MapPin size={15}/>{data?.profile.commune || 'Completa tu comuna en Mi perfil'}</span></div><div className="volunteer-profile-status"><ShieldCheck size={25}/><strong>Tu comunidad te espera</strong><span>{data?.qualifications.skills.length || 0} habilidades declaradas</span><button className="text-button" onClick={() => navigate('profile')}>Actualizar perfil <ArrowRight size={14}/></button></div></section>
    <RestrictionNotice status={data?.participationStatus}/>
    {error && <NotificationModal variant="error" message={error} onClose={() => setError('')}/>}
    <div className="stitch-columns volunteer-columns"><div className="stack">{data ? <Availability compact initialSchedule={data.availability}/> : <section className="panel" role="status">Cargando disponibilidad…</section>}<section className="panel"><div className="panel-heading"><h2><Award size={23}/> Habilidades y acreditaciones</h2><button className="text-button" onClick={() => navigate('qualifications')}>Editar <ArrowRight size={14}/></button></div><p>Revisa tus habilidades y los documentos que has compartido con el equipo.</p>{!data && !error && <p role="status">Cargando acreditaciones…</p>}<div className="skill-chips">{data?.qualifications.skills.map(item => <span className="tag" key={item.id}>{item.name}</span>)}</div>{data && latest.length === 0 && <div className="empty-state"><FileCheck2 size={28}/><p>Aún no has cargado documentos. Puedes agregarlos desde Mis documentos.</p></div>}{latest.map(document => <article className="accreditation-tile" key={document.id}><span className="tile-icon"><FileCheck2 size={23}/></span><div><h3>{document.type_name}</h3><span className={`document-status ${document.status}`}>{statuses[document.status]}</span><p>Versión {document.version}{document.expires_on && ` · Vence: ${document.expires_on.split('-').reverse().join('/')}`}</p></div><a className="icon-btn" href={document.download_url} aria-label={`Descargar ${document.type_name}`}><ArrowRight size={18}/></a></article>)}<button className="document-drop-link" onClick={() => navigate('documents')}><span className="tile-icon"><FileCheck2 size={27}/></span><strong>Carga tus certificados y antecedentes</strong><small>PDF, JPEG o PNG · Hasta 10 MB por archivo</small></button></section></div>
      <aside className="stack"><section className="panel"><div className="panel-heading"><h2><CalendarDays size={21}/> Mis actividades</h2><span className="tag">{data?.participations.total || 0} registros</span></div>{data?.participations.results.length === 0 && <div className="empty-state"><CalendarDays size={28}/><p>Cuando postules o recibas una invitación, aparecerá aquí.</p><button className="text-button" onClick={() => navigate('opportunities')}>Ver oportunidades <ArrowRight size={14}/></button></div>}{data?.participations.results.slice(0, 4).map(item => <article className={`active-assignment ${item.status === 'confirmed' ? 'confirmed' : ''}`} key={item.id}><span className="tag">{participationTitle(item)}</span><h3>{item.title}</h3><p>{item.position}</p><p><CalendarDays size={14}/>{new Date(item.starts_at).toLocaleString('es-CL', { timeZone: 'America/Santiago', dateStyle: 'medium', timeStyle: 'short' })}</p><p><MapPin size={14}/>{item.commune}</p><button className="button secondary small" onClick={() => navigate('participations')}>Ver participación</button></article>)}</section><section className="panel data-care-card"><ShieldCheck size={25}/><h2>Tu información está en tus manos</h2><p>Tus documentos son privados y tu disponibilidad la decides tú. La coordinación consulta los antecedentes que necesita para cada actividad.</p><button className="text-button" onClick={() => navigate('documents')}>Consultar mis documentos <ArrowRight size={15}/></button></section></aside>
    </div></div>;
}
