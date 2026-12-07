'use client';
// Sign-in page: visual design only. There are no accounts in the API or in the plan, so the form sends
// nothing and says so; "continue as a demo visitor" opens the same pages anyone can open today.
import {useState} from 'react';
import Icon from '../../components/platform/Icon';
import Logo from '../../components/platform/Logo';
import {usePlatformLang} from '../../lib/usePlatformLang';

export default function LoginPage() {
  const {lang, dir, t, f, toggle} = usePlatformLang();
  const l = f.login;
  const [role, setRole] = useState<'client' | 'studio'>('client');
  const [tried, setTried] = useState(false);

  return (
    <div className="mk mk-login" dir={dir} lang={lang}>
      <header className="mk-login-top">
        <a href="/" aria-label={l.back}><Logo size={32} /></a>
        <button type="button" className="mk-chip" onClick={toggle} lang={lang === 'ar' ? 'en' : 'ar'}>
          <Icon name="globe" size={16} />{t.toLang}
        </button>
      </header>
      <main className="mk-login-main">
        <section className="mk-login-brand" aria-hidden="true">
          <div className="mk-login-orb" />
          <Logo size={56} />
          <p className="mk-login-side">{l.side}</p>
          <ul>
            {l.sidePoints.map(x => <li key={x}><span><Icon name="check" size={14} /></span>{x}</li>)}
          </ul>
        </section>
        <section className="mk-card mk-login-card">
          <h1>{l.title}</h1>
          <p className="mk-muted">{l.subtitle}</p>
          <div className="mk-segment mk-login-role" role="group" aria-label={`${l.client} / ${l.studio}`}>
            <button type="button" aria-pressed={role === 'client'} onClick={() => setRole('client')}><Icon name="user" size={16} /><span>{l.client}</span></button>
            <button type="button" aria-pressed={role === 'studio'} onClick={() => setRole('studio')}><Icon name="building" size={16} /><span>{l.studio}</span></button>
          </div>
          <form className="mk-form" onSubmit={e => { e.preventDefault(); setTried(true); }} noValidate>
            <label>
              <span>{l.email}</span>
              <input type="email" name="email" autoComplete="off" dir="ltr" placeholder={l.emailPh} />
            </label>
            <label>
              <span>{l.password}</span>
              <input type="password" name="password" autoComplete="off" dir="ltr" placeholder="••••••••" />
            </label>
            <span className="mk-form-row"><span className="mk-link mk-link-off" aria-disabled="true">{l.forgot}</span></span>
            <button type="submit" className="mk-btn mk-btn-primary">{l.submit}</button>
            <p role="status" className={tried ? 'mk-login-warn' : 'mk-sr'}>{tried ? l.disabled : ''}</p>
          </form>
          <p className="mk-or"><span>{l.or}</span></p>
          <a className="mk-btn mk-btn-ghost" data-action="guest" href={role === 'client' ? '/projects' : '/company'}>
            <Icon name={role === 'client' ? 'folder' : 'dashboard'} size={18} />{role === 'client' ? l.guest : l.guestStudio}
          </a>
          <p className="mk-note"><Icon name="layers" size={14} />{l.designOnly}</p>
        </section>
      </main>
    </div>
  );
}
