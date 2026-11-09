import { useEffect, useRef, type ReactNode } from 'react';

export default function Dialog({ title, close, children }: { title: string; close: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { const d = ref.current!; d.showModal(); return () => d.close(); }, []);
  return <dialog className="modal" ref={ref} aria-labelledby="dialog-title" onCancel={e => { e.preventDefault(); close(); }}>
    <div className="dialog-heading"><h2 id="dialog-title">{title}</h2><button aria-label="Close dialog" onClick={close}>✕</button></div>
    {children}
  </dialog>;
}
