import { before, after, test } from 'node:test';
import assert from 'node:assert/strict';
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { JSDOM } from 'jsdom';
import { createServer } from 'vite';
import { installDialogSupport } from './test-support/dialogs.js';

let vite, dom, host, root, Modal, PublicRequest;
const originalFetch = globalThis.fetch, originalFormData = globalThis.FormData;
before(async () => {
  dom = new JSDOM('<div id="root"></div>', {url:'http://localhost/solicitar-apoyo'});
  installDialogSupport(dom.window);
  globalThis.window = dom.window; globalThis.document = dom.window.document;
  globalThis.FormData = dom.window.FormData; globalThis.IS_REACT_ACT_ENVIRONMENT = true;
  host = document.querySelector('#root');
  vite = await createServer({server:{middlewareMode:true,hmr:{port:24697}},appType:'custom'});
  Modal = (await vite.ssrLoadModule('/src/components/NotificationModal.jsx')).default;
  PublicRequest = (await vite.ssrLoadModule('/src/activities/PublicRequest.jsx')).default;
});
after(async () => {
  if(root) await act(()=>root.unmount());
  globalThis.fetch=originalFetch;globalThis.FormData=originalFormData;
  await vite?.close();dom?.window.close();
});
async function mount(Component, props) {
  if(root) await act(()=>root.unmount());
  root=createRoot(host);await act(async()=>root.render(React.createElement(Component,props)));
}

test('el aviso de error abre un diálogo accesible y se cierra con Aceptar o Escape', async () => {
  let closed=0;
  await mount(Modal,{variant:'error',message:'La actividad debe comenzar en el futuro.',onClose:()=>closed++});
  const dialog=host.querySelector('dialog');
  assert.equal(dialog.open,true);
  assert.match(dialog.querySelector('h2').textContent,/Revisa la información/);
  assert.equal(host.querySelector('[role="alert"]').textContent,'La actividad debe comenzar en el futuro.');
  assert.ok(dialog.getAttribute('aria-describedby'));
  await act(()=>dialog.querySelector('button').click());assert.equal(closed,1);
  const cancel=new dom.window.Event('cancel',{cancelable:true});
  await act(()=>dialog.dispatchEvent(cancel));assert.equal(closed,2);assert.equal(cancel.defaultPrevented,true);
  assert.doesNotMatch(dialog.textContent,/Operación exitosa/);
});

test('el error de fecha de una solicitud se centra sin borrar el formulario y permite reintentar', async () => {
  let submissions=0;
  globalThis.fetch=async (url,options={}) => {
    if(url==='/api/session/') return Response.json({csrf_token:'test'});
    if(url==='/api/activities/public-options/') return Response.json({skills:[],console_email:false});
    if(options.method==='POST') { submissions++;return Response.json({date:['La actividad debe comenzar en el futuro.']},{status:400}); }
    throw Error('Unexpected request');
  };
  await mount(PublicRequest,{navigate:()=>{}});
  const name=host.querySelector('input[name="contact_name"]');name.value='Contacto de la solicitud';
  for(let i=0;i<2;i++) {
    await act(async()=>host.querySelector('form').dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true})));
    const dialog=host.querySelector('dialog.notification-modal--error');assert.ok(dialog?.open);
    assert.match(dialog.textContent,/Fecha: La actividad debe comenzar en el futuro/);
    assert.equal(host.querySelector('input[name="contact_name"]').value,'Contacto de la solicitud');
    await act(()=>dialog.querySelector('button').click());assert.equal(host.querySelector('dialog'),null);
  }
  assert.equal(submissions,2);
});


test('confirmación y avisos comparten una sola capa modal y Cancelar no confirma', async()=>{
  const Confirm=(await vite.ssrLoadModule('/src/components/ConfirmationModal.jsx')).default;
  let confirmed=0;
  function Screen(){const [open,setOpen]=React.useState(true);return React.createElement(React.Fragment,null,
    open&&React.createElement(Confirm,{title:'¿Confirmar acción?',message:'Se registrará la decisión.',onConfirm:()=>{confirmed++;setOpen(false);},onClose:()=>setOpen(false)}),
    React.createElement(Modal,{variant:'error',message:'Error pendiente',onClose:()=>{}}));}
  await mount(Screen,{});
  assert.equal(host.querySelectorAll('dialog[open]').length,1);
  assert.match(host.querySelector('dialog[open]').textContent,/Confirmar acción/);
  await act(()=>[...host.querySelector('dialog[open]').querySelectorAll('button')].find(b=>b.textContent.trim()==='Cancelar').click());
  assert.equal(confirmed,0);assert.equal(host.querySelectorAll('dialog[open]').length,1);
  assert.match(host.querySelector('dialog[open]').textContent,/Error pendiente/);
});

test('Confirmar ejecuta una sola vez aunque se pulse repetidamente',async()=>{
  const Confirm=(await vite.ssrLoadModule('/src/components/ConfirmationModal.jsx')).default;let calls=0;
  await mount(Confirm,{title:'Confirmar',message:'Guardar',onConfirm:()=>calls++,onClose:()=>{}});
  const button=[...host.querySelectorAll('button')].find(b=>b.textContent.trim()==='Confirmar');
  await act(()=>{button.click();button.click();});assert.equal(calls,1);
});

test('la validación de campos se muestra como modal sin enviar el formulario',async()=>{
  const Editor=(await vite.ssrLoadModule('/src/activities/Operations.jsx')).EventEditor;let saves=0;
  await mount(Editor,{source:{skills:[],location:{is_remote:true},date:'2099-01-01',start_time:'09:00',end_time:'12:00',commune:'Renca',address:'Referencia'},options:{skills:[],professions:[],document_types:[],documents:[]},busy:false,onSave:()=>saves++});
  const input=host.querySelector('[name="title"]');
  await act(()=>input.dispatchEvent(new dom.window.Event('invalid',{bubbles:false,cancelable:true})));
  assert.equal(saves,0);assert.equal(host.querySelectorAll('dialog[open]').length,1);
  assert.match(host.querySelector('dialog[open]').textContent,/campos obligatorios/);
});


test('guardar borrador y publicar esperan Confirmar; Cancelar no llama al backend',async()=>{
 const Operations=(await vite.ssrLoadModule('/src/activities/Operations.jsx')).default;
 (await vite.ssrLoadModule('/src/api.js')).clearPrivateData();
 const request={id:'request',status:'approved',contact_name:'Contacto',organization:'Entidad',date:'2099-01-01',start_time:'09:00',end_time:'12:00',commune:'Renca',skills:[],history:[],events:[],from_account:true};
 const event={...request,id:'event',title:'Actividad',status:'draft',location:{is_remote:true},is_remote:true,positions:[],changes:[]};let writes=0;
 globalThis.fetch=async(url,options={})=>{
  if(options.method==='POST'){writes++;return Response.json({...event,status:'open'});}
  if(String(url).includes('maps/'))return Response.json({tile_url:'',geocoding_enabled:false});
  if(String(url).includes('/options/'))return Response.json({skills:[],professions:[],documents:[]});
  if(String(url).endsWith('/requests/request/'))return Response.json(request);
  if(String(url).endsWith('/events/event/'))return Response.json(event);
  return Response.json({results:[String(url).includes('/events/')?event:request],total:1,page:1});
 };
 await mount(Operations,{});
 const click=async text=>{const b=[...host.querySelectorAll('button')].find(b=>b.textContent.trim()===text);assert.ok(b,text);await act(async()=>b.click());};
 await click('Ver detalle');await click('Crear evento');
 await act(()=>host.querySelector('form.planning-form').dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true})));
 assert.match(host.querySelector('dialog[open]').textContent,/Guardar borrador/);assert.equal(writes,0);await click('Cancelar');assert.equal(writes,0);
 await click('Eventos');await click('Ver detalle');await click('Abrir convocatoria');
 assert.match(host.querySelector('dialog[open]').textContent,/Publicar convocatoria/);assert.equal(writes,0);await click('Confirmar');assert.equal(writes,1);
});


test('las invitaciones titular y respaldo requieren confirmación y muestran el error sin éxito',async()=>{
 const Participants=(await vite.ssrLoadModule('/src/activities/Participation.jsx')).default;
 (await vite.ssrLoadModule('/src/api.js')).clearPrivateData();let writes=0;
 const event={id:'event',title:'Actividad',status:'open',starts_at:'2099-01-01T09:00:00Z',ends_at:'2099-01-01T12:00:00Z',is_remote:true,positions:[{id:1,name:'Apoyo',capacity:2,required_professions:[],required_skills:[],required_documents:[],inherited_documents:[]}]};
 globalThis.fetch=async(url,options={})=>{
  if(options.method==='POST'){writes++;return Response.json({detail:'No fue posible crear la invitación.'},{status:400});}
  if(String(url).includes('/positions/'))return Response.json({results:[{id:9,name:'Ana Pérez',eligible:true,reasons:[],score:90,score_components:{},recommendation_reasons:[],distance_km:null,already_registered:false}],total:1,page:1,event_location:{is_remote:true}});
  if(String(url).endsWith('/events/event/'))return Response.json(event);
  if(String(url).includes('maps/'))return Response.json({tile_url:'',geocoding_enabled:false});
  return Response.json({results:[],total:0,page:1,stats:{}});
 };
 await mount(Participants,{mode:'matching',initialEventId:'event'});
 const click=async text=>{const b=[...host.querySelectorAll('button')].find(b=>b.textContent.trim()===text);assert.ok(b,text);await act(async()=>b.click());};
 await click('Invitar como titular');assert.equal(writes,0);assert.match(host.querySelector('dialog[open]').textContent,/Invitar como titular/);await click('Cancelar');assert.equal(writes,0);
 await click('Invitar como respaldo');assert.equal(writes,0);await click('Confirmar');assert.equal(writes,1);
 assert.match(host.querySelector('dialog[open]').textContent,/No fue posible/);assert.equal(host.querySelector('.notification-modal--success'),null);
});
