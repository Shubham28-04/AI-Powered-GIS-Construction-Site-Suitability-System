import { AnimatePresence, motion } from "framer-motion";
import { X } from "lucide-react";

import { useToast } from "../contexts/ToastContext";

export function ToastViewport() {
  const { toasts, removeToast } = useToast();

  return (
    <div className="toast-viewport">
      <AnimatePresence>
        {toasts.map((toast) => (
          <motion.div
            key={toast.id}
            initial={{ opacity: 0, y: 20, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -18, scale: 0.96 }}
            transition={{ duration: 0.18 }}
            className={`toast-card toast-card--${toast.tone}`}
          >
            <div>
              <p className="toast-card__title">{toast.title}</p>
              <p className="toast-card__message">{toast.message}</p>
            </div>
            <button type="button" onClick={() => removeToast(toast.id)} className="toast-card__close">
              <X size={16} />
            </button>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}
