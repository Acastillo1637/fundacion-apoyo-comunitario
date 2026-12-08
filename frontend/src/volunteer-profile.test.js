import { before, after, test } from 'node:test';
import assert from 'node:assert/strict';
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { JSDOM } from 'jsdom';
import { createServer } from 'vite';
import { readFile } from 'node:fs/promises';
import { installDialogSupport } from './test-support/dialogs.js';
let vite, dom, root, Field, Profile, clear, catalogue;
const originalFetch=globalThis.fetch;
before(async()=>{
 dom=new JSDOM('<div id="root"></div>',{url:'http://localhost/'});
 Object.assign(globalThis,{window:dom.window,document:dom.window.document,FormData:dom.window.FormData,HTMLElement:dom.window.HTMLElement,IS_REACT_ACT_ENVIRONMENT:true});installDialogSupport(dom.window);
 const regions=JSON.parse(await readFile('../backend/accounts/commune_regions.json','utf8'));catalogue={regions,communes:regions.flatMap(r=>r.communes)};
 vite=await createServer({server:{middlewareMode:true,hmr:false},appType:'custom'});
 Field=(await vite.ssrLoadModule('/src/volunteers/CommuneField.jsx')).default;
 Profile=(await vite.ssrLoadModule('/src/volunteers/Dashboard.jsx')).Profile;
 clear=(await vite.ssrLoadModule('/src/api.js')).clearPrivateData;
});
after(async()=>{if(root)await act(()=>root.unmount());globalThis.fetch=originalFetch;await vite?.close();dom?.window.close();});
async function mount(Component,props){if(root)await act(()=>root.unmount());clear();root=createRoot(document.querySelector('#root'));await act(async()=>root.render(React.createElement(Component,props)));}
test('cambiar región limpia la comuna y presenta solo las comunas correspondientes sin duplicados',async()=>{
 globalThis.fetch=async()=>Response.json(catalogue);await mount(Field,{initialValue:'Renca',withRegions:true});
 const select=document.querySelector('select'),input=document.querySelector('[name="commune"]');assert.equal(select.value,'13');assert.equal(input.checkValidity(),true);
 await act(()=>{select.value='16';select.dispatchEvent(new dom.window.Event('change',{bubbles:true}));});
 assert.equal(input.value,'');assert.equal(input.checkValidity(),false);
 const options=[...document.querySelectorAll('datalist option')].map(n=>n.value);assert.ok(options.includes('Chillán'));assert.ok(!options.includes('Renca'));assert.equal(new Set(options).size,options.length);
});
test('perfil muestra identidad y contacto y guarda solo los campos permitidos',async()=>{
 let sent,updated;const user={first_name:'Ana',last_name:'Pérez',email:'ana@example.org',phone:'+56912345678',commune:'Renca'};
 globalThis.fetch=async(url,options)=>{if(String(url).includes('/communes/'))return Response.json(catalogue);if(options.method==='PATCH'){sent=JSON.parse(options.body);return Response.json({...user,...sent,phone:'+56'+sent.phone});}return Response.json(user);};
 await mount(Profile,{user,setUser:value=>updated=value});assert.match(document.querySelector('.staff-account-hero').textContent,/Ana Pérez/);assert.match(document.querySelector('.staff-account-roles').textContent,/Voluntario/);assert.equal(document.querySelector('[type="email"]').readOnly,true);assert.match(document.querySelector('.staff-account-summary').textContent,/ana@example.org/);
 const phone=document.querySelector('[name="phone"]');assert.equal(phone.value,'912345678');phone.select();const paste=new dom.window.Event('paste',{bubbles:true,cancelable:true});Object.defineProperty(paste,'clipboardData',{value:{getData:()=>'9a123456789999'}});await act(()=>phone.dispatchEvent(paste));assert.equal(phone.value,'912345678');
 await act(()=>document.querySelector('form').dispatchEvent(new dom.window.Event('submit',{bubbles:true,cancelable:true})));assert.deepEqual(Object.keys(sent).sort(),['commune','first_name','last_name','phone']);assert.equal(updated.phone,'+56912345678');assert.equal(sent.commune,'Renca');
});
