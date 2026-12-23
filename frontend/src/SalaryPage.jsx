import { useEffect, useRef, useState } from 'react';
import { IndianRupee, Mail, RefreshCw, X } from 'lucide-react';
import { api } from './api';

const money = value => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(Number(value || 0));
const currentMonth = () => { const now = new Date(); return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`; };
const statusLabel = { pending: 'Not sent', sending: 'Sending', sent: 'Sent', failed: 'Failed — retry available', unknown: 'Check Gmail Sent' };

function ReviewDialog({ selection, period, configured, close, saved }) {
  const dialog = useRef(null);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState(null);
  const item = selection.item;
  const emailMode = selection.mode === 'email';
  useEffect(() => {
    dialog.current.showModal();
    if (emailMode) api(`/payroll/${item.approval.id}/email`).then(setNotice).catch(e => setError(e.message));
  }, []);
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError('');
    try {
      if (emailMode) {
        const result = await api(`/payroll/${item.approval.id}/send`, { method: 'POST' });
        saved(result.email_status === 'sent' ? 'Salary email accepted by Gmail.' : result.email_detail);
      } else {
        await api('/payroll/approve', { method: 'POST', body: JSON.stringify({ employee_id: item.id, period, fingerprint: item.fingerprint, approval_note: note }) });
        saved('Salary approved and recorded. You can now preview and send the email.');
      }
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  const record = notice?.record;
  async function resolve(result) {
    setBusy(true); setError('');
    try {
      await api(`/payroll/${record.id}/resolve-email`, { method: 'POST', body: JSON.stringify({ result, note }) });
      saved(result === 'sent' ? 'Email marked as sent after your verification.' : 'Verification saved. You may now review and retry the email.');
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  return <dialog ref={dialog} className="employee-dialog salary-dialog" onCancel={e => { e.preventDefault(); if (!busy) close(); }}>
    <button type="button" className="icon-button salary-close" aria-label="Close salary review" onClick={close} disabled={busy}><X size={21} /></button>
    <form onSubmit={submit}>
      <span className="eyebrow">{period} · SALARY WORKSPACE</span>
      <h2>{emailMode ? 'Review salary email' : 'Review salary approval'}</h2>
      {error && <p className="error-notice" role="alert">{error}</p>}
      {emailMode ? notice ? <>
        <dl className="salary-review"><dt>From</dt><dd>{notice.from || 'Configure Gmail in Settings'}</dd><dt>To</dt><dd>{notice.to}</dd><dt>Subject</dt><dd>{notice.subject}</dd><dt>Email status</dt><dd>{statusLabel[record.email_status]}</dd></dl>
        <pre className="salary-message">{notice.body}</pre>
        <p className="salary-hint">Approved {new Date(`${record.approved_at}Z`).toLocaleString()} · HR account #{record.approved_by}</p>
        <p className="salary-hint">{record.rule_reason} {record.approval_note && `HR reason: ${record.approval_note}`}</p>
        {record.email_detail && <p className="salary-hint" role="status">{record.email_detail}</p>}
        {record.email_resolution && <p className="salary-hint">{record.email_resolution}</p>}
        {record.email_status === 'unknown' && <div><p className="salary-hint">Check this recipient, month and subject in Gmail Sent before choosing a result. Allowing a retry without checking may send a duplicate.</p><label className="salary-note">Verification note<textarea value={note} onChange={e => setNote(e.target.value)} minLength={10} maxLength={500} rows={2} /></label><div className="salary-resolution"><button type="button" className="button secondary" disabled={busy || note.trim().length < 10} onClick={() => resolve('sent')}>I checked: already sent</button><button type="button" className="button secondary" disabled={busy || note.trim().length < 10} onClick={() => resolve('not_sent')}>I checked: not sent</button></div></div>}
        {!configured && <p className="salary-hint">Add Gmail credentials in your Vercel project settings and redeploy to enable sending.</p>}
      </> : <p>Loading email preview…</p> : <>
        <dl className="salary-review"><dt>Employee</dt><dd>{item.name}</dd><dt>Email</dt><dd>{item.email}</dd><dt>Salary for {period}</dt><dd><strong>{money(item.salary)}</strong></dd><dt>Recorded work</dt><dd>{item.effective_lines} effective lines · {item.leaves} leaves · {item.status}</dd></dl>
        <p className="salary-hint">{item.reason} These figures are the current employee record; check that they apply to the selected month.</p>
        <label className="salary-note">HR approval reason {item.eligible ? '(optional)' : '(required)'}<textarea value={note} onChange={e => setNote(e.target.value)} required={!item.eligible} minLength={item.eligible ? undefined : 10} maxLength={500} rows={3} placeholder="Explain why this salary is approved for the selected month." /></label>
        <p className="salary-hint">This saves a monthly approval with the amount and recipient shown above. It does not send email or transfer money. An approved record cannot be overwritten.</p>
      </>}
      <div className="modal-actions"><button type="button" className="button secondary" onClick={close} disabled={busy}>Close</button>
        {(!emailMode || (notice && ['pending', 'failed'].includes(record.email_status))) && <button className="button primary" disabled={busy || (emailMode && (!configured || !notice)) || (!emailMode && !item.eligible && note.trim().length < 10)}>{busy ? 'Working…' : emailMode ? 'Send salary email' : 'Approve salary'}</button>}
      </div>
    </form>
  </dialog>;
}

export default function SalaryPage({ settings }) {
  const [period, setPeriod] = useState(currentMonth);
  const [query, setQuery] = useState('');
  const [page, setPage] = useState(1);
  const [revision, setRevision] = useState(0);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);
  const [settingUp, setSettingUp] = useState(false);
  const [selection, setSelection] = useState(null);
  useEffect(() => {
    let active = true;
    setLoading(true); setError('');
    const timer = setTimeout(() => api(`/payroll?${new URLSearchParams({ period, q: query, page })}`)
      .then(result => { if (active) setData(result); })
      .catch(e => { if (active) { setError(e.message); setData(null); } })
      .finally(() => { if (active) setLoading(false); }), 200);
    return () => { active = false; clearTimeout(timer); };
  }, [period, query, page, revision]);
  async function setup() {
    setSettingUp(true); setError('');
    try { await api('/payroll/setup', { method: 'POST' }); setRevision(x => x + 1); }
    catch (e) { setError(e.message); } finally { setSettingUp(false); }
  }
  return <>
    <div className="page-heading"><div><span className="eyebrow">REVIEW, APPROVE, NOTIFY</span><h1>Salary & email</h1><p>Monthly salary approvals and employee notifications, in one place.</p></div><button className="button secondary" disabled={loading} onClick={() => setRevision(x => x + 1)}><RefreshCw size={16} />Refresh</button></div>
    <div className="panel salary-toolbar"><label>Salary month<input aria-label="Salary month" type="month" value={period} onChange={e => { if (e.target.value) { setPeriod(e.target.value); setPage(1); setMessage(''); } }} /></label><label>Find an employee<input aria-label="Find salary employee" type="search" maxLength={120} placeholder="Search name or email" value={query} onChange={e => { setQuery(e.target.value); setPage(1); }} /></label><div><strong>{data?.approved_count || 0} approved</strong><span>{money(data?.approved_total)} for this month</span></div></div>
    {error && <p className="error-notice" role="alert">{error}</p>}
    {message && <p className="salary-feedback" role="status">{message}</p>}
    {loading ? <p className="salary-hint">Loading salary records…</p> : data?.setup_required ? <section className="panel settings-card"><h2>Enable monthly salary records</h2><p>Create the salary history table in your connected database. Your existing employees and accounts stay intact.</p><button className="button primary" onClick={setup} disabled={settingUp}>{settingUp ? 'Enabling…' : 'Enable salary records'}</button></section> : data && <>
      <section className="panel"><div className="table-scroll"><table className="salary-table"><thead><tr><th>Employee</th><th>Salary (INR)</th><th>Review / approval</th><th>Email</th><th>Action</th></tr></thead><tbody>
        {data.items.map(item => <tr key={item.id}><td><strong>{item.approval?.name || item.name}</strong><small>{item.approval?.email || item.email}</small></td><td>{money(item.approval?.salary ?? item.salary)}<small>{item.approval ? 'Approved amount' : 'Current recorded amount'}</small></td><td>{item.approval ? <><span className="status active">Approved</span><small>{item.approval.approval_note || item.approval.rule_reason}</small></> : <><span className={`status ${item.eligible ? 'active' : 'on_leave'}`}>{item.eligible ? 'Rule passed' : 'HR review needed'}</span><small>{item.reason}</small></>}</td><td>{statusLabel[item.approval?.email_status] || 'Approval required'}</td><td><button className="button secondary" onClick={() => setSelection({ item, mode: item.approval ? 'email' : 'approve' })}>{item.approval ? <Mail size={15} /> : <IndianRupee size={15} />}{item.approval ? 'View email' : 'Review salary'}</button></td></tr>)}
        {!data.items.length && <tr><td colSpan={5}>No employees match this search. Add employees from the Employees page.</td></tr>}
      </tbody></table></div><div className="table-footer"><span>{data.total} employees · Page {page} of {Math.max(1, Math.ceil(data.total / 20))}</span><div><button className="button secondary" disabled={page <= 1} onClick={() => setPage(x => x - 1)}>Previous</button><button className="button secondary" disabled={page * 20 >= data.total} onClick={() => setPage(x => x + 1)}>Next</button></div></div></section>
      <p className="salary-hint">Choose a month to view its approval history. Each employee can have one approval per month. Email sending is a separate action after review. Salaries are recorded in INR; this application does not transfer money, calculate tax, or measure attendance.</p>
      {!settings?.email?.configured && <p className="salary-hint">Gmail setup is needed before sending. Open Settings for instructions. You can approve salaries now.</p>}
    </>}
    {selection && <ReviewDialog selection={selection} period={period} configured={settings?.email?.configured} close={() => setSelection(null)} saved={text => { setSelection(null); setMessage(text); setRevision(x => x + 1); }} />}
  </>;
}
