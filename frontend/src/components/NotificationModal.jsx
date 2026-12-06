import { useEffect, useId, useRef } from 'react';
import { CheckCircle2, CircleAlert, Info } from 'lucide-react';
import './NotificationModal.css';

export default function NotificationModal({ message, onClose, variant = 'success', title }) {
  const dialog = useRef(null);
  const titleId = useId();
  const messageId = useId();
  const Icon = variant === 'error' ? CircleAlert : variant === 'info' ? Info : CheckCircle2;

  useEffect(() => {
    const element = dialog.current;

    if (!element.open) element.showModal();

    return () => {
      if (element.open) element.close();
    };
  }, []);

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
