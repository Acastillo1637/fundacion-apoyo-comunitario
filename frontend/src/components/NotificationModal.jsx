import { useEffect, useId, useRef } from 'react';
import { CheckCircle2 } from 'lucide-react';
import './NotificationModal.css';

export default function NotificationModal({ message, onClose }) {
  const dialog = useRef(null);
  const titleId = useId();
  const messageId = useId();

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
      className="notification-modal"
      aria-labelledby={titleId}
      aria-describedby={messageId}
      onCancel={event => {
        event.preventDefault();
        onClose();
      }}
    >
      <CheckCircle2
        className="notification-modal-icon"
        size={60}
        aria-hidden="true"
      />

      <h2 id={titleId}>¡Operación exitosa!</h2>

      <p id={messageId}>{message}</p>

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