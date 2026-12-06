import { useEffect, useState } from 'react';
import { api } from '../api';
import { Pagination } from '../activities/Participation';
import NotificationModal from '../components/NotificationModal';

const kinds={access:'Acceso a mis datos',rectification:'Rectificación',deletion:'Eliminación',other:'Otra solicitud'};
const statuses={pending:'Pendiente',in_review:'En revisión',answered:'Respuesta registrada',rejected:'Rechazada con motivo'};

export default function PrivacyRequests({ admin = false }) {
  const [data,setData]=useState(null),[page,setPage]=useState(1),[kind,setKind]=useState('access'),[note,setNote]=useState('');
  const [answers,setAnswers]=useState({}),[busy,setBusy]=useState(false),[error,setError]=useState(''),[message,setMessage]=useState('');
  async function load(){try{setData(await api(`privacy/requests/?scope=${admin?'all':'mine'}&page=${page}`));}catch(err){setError(err.message);}}
  useEffect(()=>{setData(null);setError('');load();},[page,admin]);
  async function submit(e){e.preventDefault();setBusy(true);setError('');setMessage('');try{await api('privacy/requests/',{method:'POST',body:JSON.stringify({kind,note})});setNote('');setMessage('Solicitud registrada. Todos los administradores activos reciben una notificación.');await load();}catch(err){setError(err.message);}finally{setBusy(false);}}
  async function review(item,status){if(!window.confirm('¿Confirmas el registro de esta respuesta? La persona podrá leerla en su cuenta.'))return;setBusy(true);setError('');try{await api(`privacy/requests/${item.id}/review/`,{method:'POST',body:JSON.stringify({status,revision:item.revision,response:answers[item.id]||''})});await load();}catch(err){setError(err.message);}finally{setBusy(false);}}
  const requestForm = <section className="panel" aria-labelledby="privacy-create-title">
    <h2 id="privacy-create-title">Crear una solicitud de privacidad</h2>
    <p>Este formulario es para solicitar acceso, rectificación o eliminación de tus propios datos.</p>
    <div className="privacy-request-form"><form onSubmit={submit}><fieldset disabled={busy} className="form-fieldset"><label className="field">Nueva solicitud<select value={kind} onChange={e=>setKind(e.target.value)}>{Object.entries(kinds).map(([value,label])=><option key={value} value={value}>{label}</option>)}</select></label><label className="field">Describe lo que necesitas<textarea minLength={10} maxLength={1000} required value={note} onChange={e=>setNote(e.target.value)}/></label><p className="help">No incluyas contraseñas, documentos ni datos de otras personas. La solicitud de eliminación requiere evaluación y respuesta de administración; no borra automáticamente la cuenta.</p><button className="button primary">Enviar solicitud</button></fieldset></form></div>
  </section>;
  const inbox = <section className="panel" aria-labelledby="privacy-inbox-title">
    <h2 id="privacy-inbox-title">{admin ? 'Bandeja administrativa de privacidad' : 'Mis solicitudes de privacidad'}</h2>
    <p>{admin ? 'Revisa y responde las solicitudes recibidas de las personas registradas.' : 'Consulta el estado y las respuestas de tus solicitudes enviadas.'}</p>
    {!data&&!error&&<p role="status">Cargando solicitudes…</p>}{data?.results.map(item=><article className="contact-row" key={item.id}><h3>#{item.id} · {kinds[item.kind]}</h3>{admin&&<p>{item.owner_name}</p>}<span className="tag">{statuses[item.status]}</span><p>{item.note}</p>{item.response&&<section className="notice"><strong>Respuesta de {item.reviewer}</strong><p>{item.response}</p></section>}{admin&&['pending','in_review'].includes(item.status)&&<><label className="field">Respuesta que recibirá la persona<textarea minLength={8} maxLength={2000} value={answers[item.id]||''} onChange={e=>setAnswers({...answers,[item.id]:e.target.value})}/></label><div className="actions">{item.status==='pending'&&<button className="button secondary small" disabled={busy} onClick={()=>review(item,'in_review')}>Tomar en revisión</button>}<button className="button primary small" disabled={busy} onClick={()=>review(item,'answered')}>Registrar respuesta</button><button className="button secondary small" disabled={busy} onClick={()=>review(item,'rejected')}>Rechazar con motivo</button></div><small>Registrar una respuesta no ejecuta eliminaciones. Describe solamente acciones que realmente se hayan realizado.</small></>}</article>)}<Pagination data={data} page={page} setPage={setPage}/>
    {data?.results.length === 0 && <div className="empty-state"><p>{admin ? 'No hay solicitudes recibidas en esta página.' : 'Todavía no has enviado solicitudes.'}</p></div>}
  </section>;
  return <div className="stack privacy-requests-page">
    {error && <NotificationModal variant="error" message={error} onClose={() => setError('')}/>}
    {message && <NotificationModal message={message} onClose={() => setMessage('')}/>}
    {admin ? inbox : requestForm}
    {admin ? requestForm : inbox}
  </div>;
}

export function PrivacyNotice({ retentionNotice }){return <section className="wrap panel"><h1>Privacidad y tratamiento de datos</h1><p>Fundación Apoyo Comunitario utiliza los datos de la cuenta, habilidades, disponibilidad y documentos para coordinar voluntariados, revisar requisitos y registrar participaciones.</p><p>Las referencias geográficas de voluntarios se redondean. Puedes calcularlas desde tu domicilio autorizando su envío a Geoapify; nuestra base no conserva la dirección completa. También puedes elegir una referencia manual. Solo su titular y el equipo autorizado pueden consultarlas. Los documentos se almacenan de manera privada.</p><p>WhatsApp es el canal de coordinación y requiere un celular chileno y autorización explícita para registrar la participación. El equipo abre enlaces oficiales y revisa y envía los mensajes manualmente. Puedes solicitar retirar esa autorización desde Solicitudes de privacidad; sin ella no se pueden iniciar nuevos contactos por WhatsApp.</p><p>Los mapas usan OpenStreetMap. El cálculo por domicilio utiliza Geoapify con autorización explícita; el proveedor puede conservar registros técnicos temporales. Consulta su política de privacidad en el formulario. La búsqueda pública de lugares de la opción manual es independiente, debe ser habilitada por administración y no admite datos personales o confidenciales. Las distancias son aproximaciones en línea recta.</p><p>Desde tu cuenta puedes registrar solicitudes de acceso a tus datos, rectificación o eliminación para que administración las atienda. Se notifican a todos los administradores activos y la respuesta queda disponible en la plataforma.</p><p>{retentionNotice || 'El plazo de conservación y los procedimientos institucionales definitivos están pendientes de aprobación antes de la puesta en producción.'}</p></section>;}
