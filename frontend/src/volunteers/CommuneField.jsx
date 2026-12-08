import { useEffect, useId, useState } from 'react';
import { api } from '../api';

export function communeKey(value) {
  return value.trim().toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g, '');
}

export default function CommuneField({ initialValue = '', value: controlledValue, onChange, withRegions = false }) {
  const id = useId();
  const [localValue, setLocalValue] = useState(initialValue);
  const value = controlledValue ?? localValue;
  function setValue(next) { setLocalValue(next); onChange?.(next); }
  const [communes, setCommunes] = useState([]);
  const [regions, setRegions] = useState([]);
  const [region, setRegion] = useState(null);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    setError('');
    api(withRegions ? 'communes/?regions=1' : 'communes/').then(data => {
      if (!Array.isArray(data.communes) || (withRegions && !data.regions?.length)) throw new Error('Catálogo no disponible');
      if (active) {
        setCommunes([...new Map(data.communes.map(name => [communeKey(name), name])).values()]);
        setRegions(data.regions || []);
      }
    })
      .catch(() => { if (active) setError('No se pudo cargar la lista de comunas.'); });
    return () => { active = false; };
  }, [attempt, withRegions]);
  const selectedRegion = region ?? regions.find(item => item.communes.some(name => communeKey(name) === communeKey(value)))?.code ?? '';
  const available = withRegions ? regions.find(item => item.code === selectedRegion)?.communes || [] : communes;
  const match = available.find(name => communeKey(name) === communeKey(value));
  const suggestions = available.filter(name => communeKey(name).includes(communeKey(value)));
  const validity = !communes.length ? 'Espera a que se cargue la lista de comunas.'
    : value && !match ? 'Selecciona una comuna válida de la lista.' : '';
  return <>{withRegions && <label className="field">Región (obligatoria)
    <select aria-label="Región" required value={selectedRegion} onChange={event => {
      const code = event.target.value; setRegion(code);
      if (!regions.find(item => item.code === code)?.communes.some(name => communeKey(name) === communeKey(value))) setValue('');
    }}><option value="">Selecciona tu región</option>{regions.map(item => <option key={item.code} value={item.code}>{item.name}</option>)}</select>
  </label>}<label className="field">Comuna (obligatoria)
    <input name="commune" required disabled={withRegions && !selectedRegion} autoComplete="off" list={id} value={value} maxLength={80}
      placeholder="Escribe para buscar tu comuna" aria-describedby={`${id}-help`}
      ref={input => { if (input) input.setCustomValidity(validity); }}
      onChange={event => setValue(event.target.value)} onBlur={() => { if (match) setValue(match); }}/>
    <datalist id={id}>{suggestions.map(name => <option key={name} value={name}/>)}</datalist>
    <small id={`${id}-help`}>{error || (communes.length ? 'Escribe y selecciona tu comuna de la lista.' : 'Cargando comunas…')}</small>
    {error && <button type="button" className="button" onClick={() => setAttempt(attempt + 1)}>Reintentar cargar comunas</button>}
  </label></>;
}
