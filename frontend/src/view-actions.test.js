import {before, after, test} from 'node:test';
import assert from 'node:assert/strict';
import React, {act} from 'react';
import {createRoot} from 'react-dom/client';
import {JSDOM} from 'jsdom';
import {createServer} from 'vite';
import {installDialogSupport} from './test-support/dialogs.js';

let vite, dom, root, host, Operations, Participants, Documents, ConfirmationModal, Pagination, documentState, clear;
const originalFetch=globalThis.fetch, originalFormData=globalThis.FormData;
const event={id:'event-qa',title:'Actividad de prueba',status:'open',date:'2099-12-04',start_time:'10:00',end_time:'12:00',
  starts_at:'2099-12-04T13:00:00Z',ends_at:'2099-12-04T15:00:00Z',commune:'En línea',address:'Actividad remota',
  public_description:'Descripción pública suficientemente extensa.',internal_notes:'',revision:0,can_edit_information:true,
  location:{is_remote:true,latitude:null,longitude:null},history:[],changes:[],positions:[101,202].map(id=>({id,name:`Función ${id}`,capacity:2,required_skills:[],required_documents:[],inherited_documents:[],desired_skills:[]}))};
before(async()=>{
  dom=new JSDOM('<div id="root"></div>',{url:'http://localhost/'});
  installDialogSupport(dom.window);
  globalThis.window=dom.window;globalThis.document=dom.window.document;globalThis.FormData=dom.window.FormData;
  globalThis.IS_REACT_ACT_ENVIRONMENT=true;
  vite=await createServer({server:{middlewareMode:true,hmr:{port:24687}},appType:'custom'});
  Operations=(await vite.ssrLoadModule('/src/activities/Operations.jsx')).default;
  Participants=(await vite.ssrLoadModule('/src/activities/Participation.jsx')).default;
  Pagination=(await vite.ssrLoadModule('/src/components/Pagination.jsx')).default;
  Documents=(await vite.ssrLoadModule('/src/volunteers/Documents.jsx')).default;
  ConfirmationModal=(await vite.ssrLoadModule('/src/components/ConfirmationModal.jsx')).default;
  clear=(await vite.ssrLoadModule('/src/api.js')).clearPrivateData;
  host=document.querySelector('#root');
});
after(async()=>{if(root)await act(()=>root.unmount());globalThis.fetch=originalFetch;globalThis.FormData=originalFormData;await vite?.close();dom?.window.close();});
async function mount(Component,props={},writes=[],reads=[]){
  if(root)await act(()=>root.unmount());clear();
  globalThis.fetch=async(url,options={})=>{
    reads.push(url);
    if(url==='/api/session/')return Response.json({csrf_token:'test'});
    if(url==='/api/documents/' && !options.body && documentState)return Response.json(documentState);
    if(options.method==='DELETE'){writes.push({url,method:options.method});documentState={...documentState,documents:documentState.documents.map(d=>({...d,original_available:false,status:'unavailable',historical_status:d.status,download_url:null}))};return Response.json(documentState.documents[0]);}
    if(options.body){writes.push({url,method:options.method,body:JSON.parse(options.body)});return Response.json(event);}
    if(url.includes('/options/'))return Response.json({skills:[],documents:[],professions:[{id:31,name:'Enfermería'}]});
    if(url.includes('/contacts/'))return Response.json({results:[],total:0});
    if(url.includes('/participants/'))return Response.json({results:url.includes('assignment=backup')?[{id:4,profile_id:22,position_id:202,position:'Función 202',name:'Respaldo QA',status:'declined',assignment:'backup',eligible:true,starts_at:event.starts_at}]:[],total:1,stats:{vacancies:[]}});
    if(url.includes('/events/event-qa/'))return Response.json(event);
    return Response.json({results:url.includes('/events/')?[event]:[],total:1});
  };
  root=createRoot(host);await act(async()=>root.render(React.createElement(Component,props)));
}
async function click(text){const button=[...host.querySelectorAll('button')].find(node=>node.textContent.trim()===text);assert.ok(button,`Botón ${text}`);await act(async()=>button.click());}

test('matching bloquea los botones cerrados y no carga candidatos desde un enlace directo',async()=>{
  try {
    for(const status of ['finished','cancelled']) {
      event.status=status;
      const selected=[],reads=[];
      await mount(Participants,{mode:'matching',onEventChange:id=>selected.push(id)});
      const button=[...host.querySelectorAll('button')].find(node=>node.textContent==='Encontrar candidatos');
      assert.equal(button.disabled,true);await act(()=>button.click());assert.deepEqual(selected,[]);
      await mount(Participants,{mode:'matching',initialEventId:event.id},[],reads);
      assert.match(host.textContent,/Convocatoria cerrada/);
      assert.equal(host.querySelector('.matching-filters'),null);
      assert.equal(reads.some(url=>url.includes('/candidates/')),false);
    }
  } finally { event.status='open'; }
});

test('paginación muestra el total y permite primera, anterior, siguiente y última sin salir de los límites',async()=>{
  const selected=[];
  await mount(Pagination,{data:{total:83,page_size:20},page:3,setPage:p=>selected.push(p)});
  assert.match(host.textContent,/Página 3 de 5/);
  for(const label of ['Primera','Anterior','Siguiente','Última']) await click(label);
  assert.deepEqual(selected,[1,2,4,5]);
  for(const page of [1,5]) {
    await mount(Pagination,{data:{total:83},page,setPage:()=>{}});
    for(const label of page===1?['Primera','Anterior']:['Siguiente','Última'])
      assert.equal([...host.querySelectorAll('button')].find(node=>node.textContent===label).disabled,true);
  }
  await mount(Pagination,{data:{count:41},page:1,setPage:()=>{},busy:true});
  assert.match(host.textContent,/Página 1 de 3/);
  assert.ok([...host.querySelectorAll('button')].every(node=>node.disabled));
});
test('editar información publicada abre un formulario funcional y conserva los campos logísticos',async()=>{
  const writes=[];await mount(Operations,{},writes);await click('Eventos');await click('Ver detalle');await click('Editar información publicada');
  const form=host.querySelector('.published-information-editor form');assert.ok(form);
  assert.equal(form.querySelector('input[type="checkbox"]'),null);
  form.elements.reason.value='Corrección solicitada por coordinación';
  form.elements.title.value='Título público actualizado';
  await act(async()=>form.dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true})));
  assert.equal(writes.length,1);assert.equal(writes[0].method,'PATCH');
  assert.deepEqual(Object.keys(writes[0].body).sort(),['internal_notes','public_description','reason','revision','title']);
  assert.equal(writes[0].body.title,'Título público actualizado');
  assert.equal([...host.querySelectorAll('button')].find(node=>node.textContent==='Finalizar actividad').disabled,true);
});
test('cancelar la edición no envía cambios',async()=>{
  const writes=[];await mount(Operations,{},writes);await click('Eventos');await click('Ver detalle');await click('Editar información publicada');await click('Cancelar edición');
  assert.equal(host.querySelector('.published-information-editor'),null);assert.equal(writes.length,0);
});

test('editar condiciones conserva funciones y envía profesiones obligatorias con motivo y revisión',async()=>{
  const writes=[];const previous=window.confirm;window.confirm=()=>true;
  try{
    await mount(Operations,{},writes);await click('Eventos');await click('Ver detalle');await click('Editar condiciones y solicitar reconfirmación');
    const form=host.querySelector('form.planning-form');assert.ok(form);
    assert.match(host.textContent,/se liberan los cupos confirmados/);
    const profession=[...form.querySelectorAll('label')].find(label=>label.textContent==='Enfermería').querySelector('input');
    await act(async()=>profession.click());
    form.elements.reason.value='Nueva necesidad profesional de la actividad';
    await act(async()=>form.dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true})));
    assert.equal(writes.length,0);await click('Confirmar');
    assert.equal(writes.length,1);assert.match(writes[0].url,/events\/event-qa\/logistics\/$/);
    assert.equal(writes[0].method,'PUT');assert.equal(writes[0].body.revision,0);
    assert.equal(writes[0].body.positions[0].id,101);
    assert.deepEqual(writes[0].body.positions[0].required_professions,[31]);
    assert.ok(writes[0].body.reason.length>=8);
  }finally{window.confirm=previous;}
});

test('cancelar la confirmación de cambios logísticos no modifica la convocatoria',async()=>{
  const writes=[];const previous=window.confirm;window.confirm=()=>false;
  try{
    await mount(Operations,{},writes);await click('Eventos');await click('Ver detalle');await click('Editar condiciones y solicitar reconfirmación');
    const form=host.querySelector('form.planning-form');form.elements.reason.value='Cambio que se cancela';
    await act(async()=>form.dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true})));
    await click('Cancelar');assert.equal(writes.length,0);assert.ok(host.querySelector('form.planning-form'));
  }finally{window.confirm=previous;}
});
test('el editor de borrador conserva la ubicación remota al guardar',async()=>{
  const writes=[];event.status='draft';event.can_edit_information=false;
  try{
    await mount(Operations,{},writes);await click('Eventos');await click('Ver detalle');await click('Editar borrador');
    const form=host.querySelector('form.planning-form');assert.ok(form);
    assert.equal(form.querySelector('input[type="checkbox"]').checked,true);
    await act(async()=>form.dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true})));
    assert.equal(writes.length,0);await click('Confirmar');
    assert.equal(writes[0].method,'PUT');assert.equal(writes[0].body.is_remote,true);
    assert.equal(writes[0].body.latitude,null);assert.equal(writes[0].body.commune,'En línea');
    assert.equal(writes[0].body.positions.length,2);
  }finally{event.status='open';event.can_edit_information=true;}
});
test('reinvitación de respaldo conserva su función aunque otra sea la primera del evento',async()=>{
  const writes=[];await mount(Participants,{initialEventId:event.id},writes);await click('Volver a invitar como respaldo');assert.equal(writes.length,0);await click('Confirmar');
  assert.deepEqual(writes[0].body,{profile_id:22,position_id:202,assignment:'backup'});
});
test('seleccionar y cambiar convocatoria notifica al router para conservar el destino al recargar',async()=>{
  const selected=[];await mount(Participants,{onEventChange:id=>selected.push(id)});await click('Administrar participantes');assert.deepEqual(selected,[event.id]);
  await mount(Participants,{initialEventId:event.id,onEventChange:id=>selected.push(id)});await click('Cambiar evento');assert.deepEqual(selected,[event.id,null]);
});
test('el bloqueo seguro de cargas se explica y mantiene accesible el historial documental',async()=>{
  documentState={upload_available:false,upload_unavailable_reason:'Carga bloqueada por seguridad.',antimalware_required:true,
    required_type_ids:[],types:[{id:1,name:'Documento',is_active:true}],used_bytes:0,quota_bytes:52428800,max_file_bytes:10485760,
    documents:[{id:'old-doc',document_type:1,type_name:'Documento anterior',version:1,status:'validated',scan_status:'clean',download_url:'/api/documents/old-doc/download/'}]};
  const writes=[];
  try{
    await mount(Documents,{},writes);
    assert.equal(host.querySelector('fieldset').disabled,true);
    assert.match(host.textContent,/Carga bloqueada por seguridad/);
    assert.match(host.textContent,/Documento anterior/);
    assert.ok(host.querySelector('a[href="/api/documents/old-doc/download/"]'));
    await act(async()=>host.querySelector('form').dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true})));
    assert.equal(writes.length,0);
    assert.match(host.querySelector('[role="alert"]').textContent,/Carga bloqueada/);
  }finally{documentState=null;}
});
test('el modal de confirmación no ejecuta la acción al abrir, cancelar o pulsar Escape',async()=>{
  let confirmed=0,cancelled=0;
  const props={title:'Confirmar cambio',message:'Revisa antes de continuar.',onConfirm:()=>confirmed++,onClose:()=>cancelled++};
  await mount(ConfirmationModal,props);
  assert.equal(host.querySelector('dialog').open,true);assert.equal(confirmed,0);
  await click('Cancelar');assert.equal(cancelled,1);assert.equal(confirmed,0);
  const cancel=new dom.window.Event('cancel',{bubbles:false,cancelable:true});
  await act(()=>host.querySelector('dialog').dispatchEvent(cancel));
  assert.equal(cancel.defaultPrevented,true);assert.equal(cancelled,2);assert.equal(confirmed,0);
  await click('Confirmar');assert.equal(confirmed,1);
});


test('original no disponible muestra incidencia e historial sin ofrecer descarga',async()=>{
  documentState={upload_available:true,required_type_ids:[],types:[{id:1,name:'Documento',is_active:true}],used_bytes:10,quota_bytes:52428800,max_file_bytes:10485760,
    documents:[{id:'missing-original',document_type:1,type_name:'Certificado histórico',version:1,status:'unavailable',historical_status:'rejected',original_available:false,original_unavailable_at:'2026-12-04T12:00:00Z',original_unavailable_reason:'Original no localizado durante la recuperación.',download_url:null}]};
  try{
    await mount(Documents);
    assert.match(host.textContent,/Original no disponible/);
    assert.match(host.textContent,/Estado histórico: Rechazado/);
    assert.match(host.textContent,/Carga una nueva versión/);
    assert.equal(host.querySelector('a[href*="download"]'),null);
  }finally{documentState=null;}
});


test('eliminar una versión confirma antes de llamar a DELETE y conserva el historial visible',async()=>{
 documentState={upload_available:true,required_type_ids:[],types:[{id:1,name:'Certificado',is_active:true}],used_bytes:10,quota_bytes:1024,max_file_bytes:1024,antimalware_required:true,
 documents:[{id:'version',document_type:1,type_name:'Certificado',version:1,status:'validated',original_available:true,scan_status:'clean',observation:'Revisión anterior',download_url:'/api/documents/version/download/'}]};
 const writes=[];
 try{
  await mount(Documents,{},writes);await click('Eliminar versión');assert.equal(writes.length,0);await click('Cancelar');assert.equal(writes.length,0);
  await click('Eliminar versión');await click('Confirmar');assert.deepEqual(writes,[{url:'/api/documents/version/',method:'DELETE'}]);
  assert.match(host.textContent,/Revisión anterior/);assert.match(host.textContent,/Historial de versiones/);
  assert.equal(host.querySelector('a[href="/api/documents/version/download/"]'),null);
  assert.equal([...host.querySelectorAll('button')].some(b=>b.textContent==='Eliminar versión'),false);
 }finally{documentState=null;}
});
