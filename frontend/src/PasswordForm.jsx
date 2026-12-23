import { useState } from 'react';
import { api, setSession } from './api';

export default function PasswordForm() {
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  async function submit(e) {
    e.preventDefault();
    if (next !== confirm) { setMessage('New passwords do not match.'); return; }
    setBusy(true); setMessage('');
    try {
      setSession(await api('/auth/password', { method: 'POST', body: JSON.stringify({ current_password: current, new_password: next }) }));
      setCurrent(''); setNext(''); setConfirm(''); setMessage('Password changed. Other sessions have been signed out.');
    } catch (error) { setMessage(error.message); } finally { setBusy(false); }
  }
  return <form className="password-form" onSubmit={submit}><h3>Change your password</h3><label>Current password<input type="password" autoComplete="current-password" required maxLength={256} value={current} onChange={e => setCurrent(e.target.value)} /></label><label>New password<input type="password" autoComplete="new-password" required minLength={12} maxLength={256} value={next} onChange={e => setNext(e.target.value)} /></label><label>Confirm new password<input type="password" autoComplete="new-password" required minLength={12} maxLength={256} value={confirm} onChange={e => setConfirm(e.target.value)} /></label><p className="settings-help">Use at least 12 characters.</p>{message && <p role="status">{message}</p>}<button className="button secondary" disabled={busy}>{busy ? 'Changing…' : 'Change password'}</button></form>;
}
