import { useEffect, useId, useRef } from 'react';
import { CheckCircle2, CircleAlert, Info } from 'lucide-react';
import './NotificationModal.css';

// Native dialogs share a queue so nested screens never stack their backdrops.
const dialogs = [];
export function useModalDialog(dialog) {
  useEffect(() => {
    const element = dialog.current;
    dialogs.push(element);
    if (dialogs[0] === element && !element.open) element.showModal();
    return () => {
      const index = dialogs.indexOf(element);
      if (index >= 0) dialogs.splice(index, 1);
      if (element.open) element.close();
      if (dialogs[0]?.isConnected && !dialogs[0].open) dialogs[0].showModal();
    };
  }, [dialog]);
}

export function showValidation(event, setError) {
  event.preventDefault();
  const input = event.target;
  input.setAttribute('aria-invalid', 'true');
  setError(previous => previous || (input.validity.valueMissing ? 'Completa los campos obligatorios antes de continuar.' : input.validationMessage || 'Revisa los datos ingresados.'));
}

export default function NotificationModal({ message, onClose, variant = 'success', title }) {
  const dialog = useRef(null);
  const titleId = useId();
  const messageId = useId();
  const Icon = variant === 'error' ? CircleAlert : variant === 'info' ? Info : CheckCircle2;

  useModalDialog(dialog);

  return (
    <dialog
      ref={dialog}
      className={`notification-modal notification-modal--${variant}`}
      aria-labelledby={titleId}
      aria-describedby={messageId}
      onCancel={event => {
        event.preventDefault();
        onClose();
      }}
    >
      <Icon
        className="notification-modal-icon"
        size={60}
        aria-hidden="true"
      />

      <h2 id={titleId}>{title || (variant === 'error' ? 'Revisa la información' : variant === 'info' ? 'Información' : '¡Operación exitosa!')}</h2>

      <p id={messageId} role={variant === 'error' ? 'alert' : undefined}>{message}</p>

      <button
        type="button"
        className="button primary"
        onClick={onClose}
        autoFocus
      >
        Aceptar
      </button>
    </dialog>
  );
}
