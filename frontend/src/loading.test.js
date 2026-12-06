import { before, after, test } from 'node:test';
import assert from 'node:assert/strict';
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import { JSDOM } from 'jsdom';
import { createServer } from 'vite';

let vite, dom, App, root;
const originalFetch = globalThis.fetch;
before(async () => {
  dom = new JSDOM('<div id="root"></div>', {url:'http://localhost/'});
  globalThis.window=dom.window; globalThis.document=dom.window.document;
  globalThis.IS_REACT_ACT_ENVIRONMENT=true;
  vite=await createServer({server:{middlewareMode:true,hmr:{port:24691}},appType:'custom'});
  App=(await vite.ssrLoadModule('/src/App.jsx')).default;
});
after(async () => {
  if(root) await act(()=>root.unmount());
  globalThis.fetch=originalFetch; await vite?.close(); dom?.window.close();
});

test('la portada aparece sin esperar la sesión y una ruta privada sigue protegida', async () => {
  const finish=[];
  globalThis.fetch=()=>new Promise(resolve=>finish.push(()=>resolve(Response.json({user:null,csrf_token:'test',results:[]}))));
  const host=document.querySelector('#root');
  root=createRoot(host);
  await act(async()=>root.render(React.createElement(MemoryRouter,{initialEntries:['/']},React.createElement(App))));
  assert.match(host.textContent,/personas dispuestas a ayudar/);
  assert.doesNotMatch(host.textContent,/Comprobando tu sesión/);
  await act(()=>root.unmount()); root=createRoot(host);
  await act(async()=>root.render(React.createElement(MemoryRouter,{initialEntries:['/usuarios']},React.createElement(App))));
  assert.match(host.textContent,/Comprobando tu sesión/);
  assert.doesNotMatch(host.textContent,/Exportar voluntarios|Crear cuenta|Administrar usuarios/);
  await act(()=>root.unmount()); root=null;
  await act(async()=>{ finish.forEach(resolve=>resolve()); });
});
