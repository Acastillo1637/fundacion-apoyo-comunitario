import { test } from 'node:test';
import assert from 'node:assert/strict';
import { filterCatalog, groupSkills } from './volunteers/skill-categories.js';

test('buscar sin tildes y mostrar seleccionadas no modifica la declaración', () => {
  const entries = [{id:1,name:'Jardinería',category:'field'}, {id:2,name:'Logística',category:'logistics'}];
  const selected = [1,2];
  assert.deepEqual(filterCatalog(entries,'jardineria',true,selected).map(entry=>entry.id), [1]);
  assert.deepEqual(selected, [1,2]);
  assert.equal(filterCatalog(entries,'sin coincidencia',false,selected).length, 0);
  assert.equal(filterCatalog(entries,'',false,selected).length, 2);
});

test('las categorías desconocidas o antiguas siguen visibles sin duplicar opciones', () => {
  const groups = groupSkills([{id:1,name:'Ayuda',category:'new'}, {id:2,name:'Animales',category:'animals'}, {id:3,name:'Otra'}]);
  assert.deepEqual(groups.map(group=>group.id), ['community','animals']);
  assert.deepEqual(groups.flatMap(group=>group.entries.map(entry=>entry.id)), [1,3,2]);
});
