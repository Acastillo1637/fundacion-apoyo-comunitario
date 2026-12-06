export const SKILL_CATEGORIES = [
  ['community', 'Comunidad y acompañamiento'],
  ['field', 'Apoyo en terreno'],
  ['logistics', 'Organización y logística'],
  ['animals', 'Cuidado animal'],
  ['communication', 'Comunicación y tecnología'],
  ['education', 'Educación y primeros auxilios'],
];
const normalize = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('es');
export function filterCatalog(entries, query, onlySelected, selected) {
  const term = normalize(query.trim());
  return entries.filter(entry => (!onlySelected || selected.includes(entry.id)) &&
    normalize(`${entry.name} ${entry.description || ''}`).includes(term));
}
export function groupSkills(entries) {
  return SKILL_CATEGORIES.map(([id, label]) => ({ id, label,
    entries: entries.filter(entry => (SKILL_CATEGORIES.some(([key]) => key === entry.category) ? entry.category : 'community') === id),
  })).filter(group => group.entries.length);
}
