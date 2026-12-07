'use client';
// Proposal & approval (UI only). Reads the open project's current spec and its scope report
// (GET /sessions/{id}/scope). TODO(6.1): submit/lock/withdraw are not built in the API yet, so the
// review checkbox, the send button and withdraw are disabled and the page lists what is needed.
import {useEffect, useState} from 'react';
import AppShell from '../../components/platform/AppShell';
import Icon from '../../components/platform/Icon';
import ProjectJourney from '../../components/platform/ProjectJourney';
import {EmptyState, NeedsCard, PageHeader, ProjectGate, StateBadge, appName} from '../../components/platform/PageParts';
import type {Feature} from '../../lib/contracts';
import {useCurrentProject} from '../../lib/projects';
import {fitTone, getScope, num, type ScopeReport} from '../../lib/scope';
import {useShellLang} from '../../lib/usePlatformLang';

function Proposal() {
  const {t, f, p, lang} = useShellLang();
  const r = f.proposal, L = f.labels;
  const {session, status, error} = useCurrentProject();
  const [scope, setScope] = useState<ScopeReport | null>(null);
  const [scopeError, setScopeError] = useState(false);
  const spec = session?.spec ?? null;

  useEffect(() => {
    if (!session?.spec) return;
    getScope(session.id).then(setScope).catch(() => setScopeError(true));
  }, [session?.id, session?.version, session?.spec]);

  const feasibility = new Map(scope?.feasibility.map(x => [x.feature_id, x]) ?? []);
  const groups: [string, Feature[], string][] = spec ? [
    [r.included, spec.features.filter(x => (x.status ?? 'included') === 'included'), 'approved'],
    [r.review, spec.features.filter(x => x.status === 'needs_review'), 'review'],
    [r.excluded, spec.features.filter(x => x.status === 'excluded'), 'closed'],
  ] : [];
  const c = spec?.constraints ?? {};
  const budget = c.budget_sar_max ? `${c.budget_sar_min ? num(c.budget_sar_min, lang) + '–' : ''}${num(c.budget_sar_max, lang)} ${r.sar}` : r.notSet;

  return (
    <div className="mk-page">
      <PageHeader title={t.nav.proposal} subtitle={r.subtitle} actions={spec && (
        <>
          <a className="mk-btn mk-btn-ghost mk-btn-sm" href="/editor"><Icon name="pen" size={18} />{r.edit}</a>
          <button type="button" className="mk-btn mk-btn-primary mk-btn-sm" disabled aria-describedby="mk-needs">
            <Icon name="arrow" size={18} />{r.send}
          </button>
        </>
      )} />
      <ProjectGate status={status} error={error}>
        {!spec || !session ? (
          <EmptyState icon="doc" title={p.projects.unnamed} body={p.common.noPrototype}>
            <a className="mk-btn mk-btn-primary mk-btn-sm" href="/workspace"><Icon name="chat" size={18} />{p.common.goChat}</a>
          </EmptyState>
        ) : (
          <>
            <ProjectJourney state={session.state} />
            <div className="mk-proposal">
              <div className="mk-proposal-main">
                <section className="mk-card">
                  <div className="mk-proposal-title">
                    <div>
                      <p className="mk-label">{r.summary}</p>
                      <h2>{appName(spec)}</h2>
                    </div>
                    <div className="mk-meta-row">
                      <StateBadge state={session.state} />
                      <span className="mk-badge">{p.common.version} <bdi>v{session.version}</bdi></span>
                      {session.mode === 'fixture' && <span className="mk-badge">{p.common.demo}</span>}
                    </div>
                  </div>
                  <dl className="mk-facts">
                    <div><dt>{r.purpose}</dt><dd><bdi>{spec.meta.purpose}</bdi></dd></div>
                    <div><dt>{r.category}</dt><dd>{L.category[spec.meta.category] ?? spec.meta.category}</dd></div>
                    <div><dt>{r.platforms}</dt><dd><bdi>{spec.meta.platforms.join(' · ')}</bdi></dd></div>
                    {!!spec.meta.users?.length && <div><dt>{r.users}</dt><dd><bdi>{spec.meta.users.join('، ')}</bdi></dd></div>}
                  </dl>
                </section>

                <section className="mk-card">
                  <h2 className="mk-card-title">{r.features} · {spec.features.length}</h2>
                  <div className="mk-feature-cols">
                    {groups.map(([title, list, tone]) => (
                      <div key={title} className="mk-feature-col">
                        <p className="mk-label"><span className={`mk-badge mk-badge-${tone}`}>{title} · {list.length}</span></p>
                        {list.length === 0 ? <p className="mk-muted">{r.noneHere}</p> : (
                          <ul className="mk-flist">
                            {list.map(x => {
                              const fe = feasibility.get(x.catalog_id ?? x.title ?? '');
                              return (
                                <li key={x.id}>
                                  <strong><bdi>{x.title || x.catalog_id || x.id}</bdi></strong>
                                  <span className="mk-flist-tags">
                                    {x.priority && <span className="mk-badge">{L.priority[x.priority]}</span>}
                                    {x.source && x.source !== 'client' && <span className="mk-badge">{L.source[x.source]}</span>}
                                    {fe && fe.status !== 'supported' && (
                                      <span className={`mk-badge mk-badge-${fitTone(fe.status)}`} title={fe.reason}>{L.feasibility[fe.status] ?? fe.status}</span>
                                    )}
                                  </span>
                                </li>
                              );
                            })}
                          </ul>
                        )}
                      </div>
                    ))}
                  </div>
                </section>

                <section className="mk-card">
                  <h2 className="mk-card-title">{r.screens} · {spec.screens.length}</h2>
                  <ul className="mk-chips">{spec.screens.map(s => <li key={s.id}><bdi>{s.title || s.id}</bdi></li>)}</ul>
                </section>

                {(!!spec.assumptions?.length || !!spec.open_questions?.length) && (
                  <div className="mk-two">
                    {!!spec.assumptions?.length && (
                      <section className="mk-card"><h2 className="mk-card-title">{r.assumptions}</h2>
                        <ul className="mk-bullets">{spec.assumptions.map(a => <li key={a}><bdi>{a}</bdi></li>)}</ul></section>
                    )}
                    {!!spec.open_questions?.length && (
                      <section className="mk-card"><h2 className="mk-card-title">{r.questions}</h2>
                        <ul className="mk-bullets">{spec.open_questions.map(a => <li key={a}><bdi>{a}</bdi></li>)}</ul></section>
                    )}
                  </div>
                )}
              </div>

              <aside className="mk-proposal-side">
                <section className="mk-card mk-budget">
                  <h2 className="mk-card-title">{r.budget}</h2>
                  <dl className="mk-facts">
                    <div><dt>{r.clientBudget}</dt><dd><bdi>{budget}</bdi></dd></div>
                    <div><dt>{r.deadline}</dt><dd>{c.deadline_weeks ? `${c.deadline_weeks} ${r.weeks}` : r.notSet}</dd></div>
                  </dl>
                  {scope ? (
                    <>
                      <p className="mk-label">{r.estimate}</p>
                      <p className="mk-big"><bdi>{num(scope.estimate.sar_min, lang)}–{num(scope.estimate.sar_max, lang)}</bdi> <small>{r.sar}</small></p>
                      <p className="mk-muted">{r.hours}: <bdi>{num(scope.estimate.hours_min, lang)}–{num(scope.estimate.hours_max, lang)}</bdi></p>
                      <p className="mk-meta-row"><span className={`mk-badge mk-badge-${fitTone(scope.budget_fit)}`}>{L.fit[scope.budget_fit] ?? scope.budget_fit}</span></p>
                      {scope.estimate.unpriced.length > 0 && (
                        <div><p className="mk-label">{r.unpriced}</p>
                          <ul className="mk-bullets">{scope.estimate.unpriced.map(u => <li key={u}><bdi>{u}</bdi></li>)}</ul></div>
                      )}
                      <p className="mk-note"><Icon name="gauge" size={14} />
                        {r.estimateNote} ({L.estimateSource[scope.estimate.source] ?? scope.estimate.source})</p>
                    </>
                  ) : <p className="mk-muted" role="status">{scopeError ? r.scopeError : p.common.loading}</p>}
                </section>

                <section className="mk-card mk-submit">
                  <h2 className="mk-card-title">{r.submitTitle}</h2>
                  <label className="mk-check" aria-disabled="true">
                    <input type="checkbox" disabled aria-describedby="mk-needs" />
                    <span>{r.reviewed}</span>
                  </label>
                  <p className="mk-note"><Icon name="settings" size={14} />{r.lockNote}</p>
                  <div className="mk-submit-actions">
                    <button type="button" className="mk-btn mk-btn-primary mk-btn-sm" disabled aria-describedby="mk-needs">{r.send}</button>
                    <button type="button" className="mk-btn mk-btn-ghost mk-btn-sm" disabled aria-describedby="mk-needs">{r.withdraw}</button>
                  </div>
                </section>
                <NeedsCard items={f.needs.proposal} />
              </aside>
            </div>
          </>
        )}
      </ProjectGate>
    </div>
  );
}

export default function ProposalPage() {
  return <AppShell active="proposal"><Proposal /></AppShell>;
}
