import { useEffect, useId, useRef } from 'react';
import { AlertCircle } from 'lucide-react';
import './NotificationModal.css';

export default function ConfirmationModal({
  title,
  message,
  onConfirm,
  onClose
}) {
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
      <AlertCircle
        className="notification-modal-icon"
        size={60}
        style={{ color: '#e5a000' }}
        aria-hidden="true"
      />

      <h2 id={titleId}>{title}</h2>

      <p id={messageId}>{message}</p>

      <div className="confirmation-modal-actions">
        <button
          type="button"
          className="button secondary"
          onClick={onClose}
          autoFocus
        >
          Cancelar
        </button>

        <button
          type="button"
          className="button primary"
          onClick={onConfirm}
        >
          Aceptar
        </button>
      </div>
    </dialog>
  );
}