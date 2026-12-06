export const slogan = 'Conectamos personas, multiplicamos la ayuda';
export function FoundationLogo({ large = false }) {
  return <picture style={{display:'inline-flex',flexShrink:0}}><source srcSet="/brand/fundacion-logo.6d7df184706f.webp" type="image/webp"/><img className={`foundation-logo ${large ? 'large' : ''}`} src="/brand/fundacion-logo.png?v=2" alt="Logo oficial de Fundación Apoyo Comunitario" width="1254" height="1254"/></picture>;
}
