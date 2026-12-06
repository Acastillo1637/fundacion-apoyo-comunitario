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
