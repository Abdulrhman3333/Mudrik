'use client';
// Company dashboard (UI only). TODO(6.2): the API has no submissions list, decisions or catalog import yet,
// so the counters show "—", the inbox is empty and the decision buttons are disabled. The review panel
// previews the project open in this browser with real data (spec, scope report, versions), clearly
// labelled as a preview and not as a proposal a client sent.
import {useEffect, useState} from 'react';
import AppShell from '../../components/platform/AppShell';
import Icon from '../../components/platform/Icon';
import PhonePreview from '../../components/platform/PhonePreview';
import ProjectJourney from '../../components/platform/ProjectJourney';
import {NeedsCard, PageHeader, StateBadge, appName} from '../../components/platform/PageParts';
import {listVersions, type VersionInfo} from '../../lib/api';
import {useCurrentProject} from '../../lib/projects';
import {fitTone, getScope, num, type ScopeReport} from '../../lib/scope';
import {useShellLang} from '../../lib/usePlatformLang';

function Company() {
  const {t, f, p, lang} = useShellLang();
  const c = f.company, L = f.labels;
  const {session, status} = useCurrentProject();
  const [scope, setScope] = useState<ScopeReport | null>(null);
  const [versions, setVersions] = useState<VersionInfo[]>([]);
  const spec = session?.spec ?? null;

  useEffect(() => {
    if (!session?.spec) return;
    getScope(session.id).then(setScope).catch(() => setScope(null));
    listVersions(session.id).then(v => setVersions(v.versions)).catch(() => setVersions([]));
  }, [session?.id, session?.spec]);

  const stats: [string, string][] = [['doc', c.pending], ['eye', c.inReview], ['check', c.approved], ['history', c.changes]];
  const flagged = scope?.feasibility.filter(x => x.status !== 'supported') ?? [];

  return (
    <div className="mk-page">
      <PageHeader title={t.nav.company} subtitle={c.subtitle} actions={
        <button type="button" className="mk-btn mk-btn-ghost mk-btn-sm" disabled aria-describedby="mk-needs-company">
          <Icon name="plus" size={18} />{c.importCsv}
        </button>
      } />
      <p className="mk-note"><Icon name="user" size={14} />{c.noAuth}</p>

      <ul className="mk-stats">
        {stats.map(([icon, label]) => (
          <li key={label} className="mk-card mk-stat">
            <span className="mk-feature-icon"><Icon name={icon} size={20} /></span>
            <span><small>{label}</small><strong aria-describedby="mk-needs-company">—</strong></span>
          </li>
        ))}
      </ul>

      <section className="mk-card mk-inbox">
        <h2 className="mk-card-title">{c.inbox}</h2>
        <div className="mk-table" role="table" aria-label={c.inbox}>
          <div role="row" className="mk-table-head">{c.cols.map(col => <span role="columnheader" key={col}>{col}</span>)}</div>
          <div role="row" className="mk-table-empty">
            <span role="cell">
              <Icon name="doc" size={22} />
              <strong>{c.inboxEmpty}</strong>
              <small>{c.inboxEmptyBody}</small>
            </span>
          </div>
        </div>
      </section>

      <section className="mk-review">
        <div className="mk-section-head">
          <h2>{c.reviewTitle}</h2>
          <p className="mk-note"><Icon name="eye" size={14} />{c.reviewNote}</p>
        </div>
        {status === 'loading' ? <p className="mk-muted" role="status">{p.common.loading}</p>
          : !spec || !session ? (
            <div className="mk-card mk-empty">
              <p>{c.noProject}</p>
              <div className="mk-empty-actions">
                <a className="mk-btn mk-btn-ghost mk-btn-sm" href="/projects"><Icon name="folder" size={18} />{p.common.goProjects}</a>
              </div>
            </div>
          ) : (
            <div className="mk-review-grid">
              <div className="mk-stage">
                <PhonePreview spec={spec} title={appName(spec)} />
                <p className="mk-label">{p.common.readOnly}</p>
              </div>
              <div className="mk-review-side">
                <section className="mk-card">
                  <div className="mk-proposal-title">
                    <div><p className="mk-label">{p.common.project}</p><h2>{appName(spec)}</h2></div>
                    <div className="mk-meta-row">
                      <StateBadge state={session.state} />
                      <span className="mk-badge"><bdi>v{session.version}</bdi></span>
                    </div>
                  </div>
                  {scope && (
                    <dl className="mk-facts">
                      <div><dt>{f.proposal.estimate}</dt><dd><bdi>{num(scope.estimate.sar_min, lang)}–{num(scope.estimate.sar_max, lang)} {f.proposal.sar}</bdi></dd></div>
                      <div><dt>{f.proposal.hours}</dt><dd><bdi>{num(scope.estimate.hours_min, lang)}–{num(scope.estimate.hours_max, lang)}</bdi></dd></div>
                      <div><dt>{c.cols[1]}</dt><dd><span className={`mk-badge mk-badge-${fitTone(scope.budget_fit)}`}>{L.fit[scope.budget_fit] ?? scope.budget_fit}</span></dd></div>
                    </dl>
                  )}
                </section>
                <section className="mk-card">
                  <h2 className="mk-card-title">{c.feasibility}{scope && <> · <bdi>{scope.feasibility.length}</bdi></>}</h2>
                  {scope && (
                    <>
                      <p className="mk-meta-row">
                        <span className="mk-badge mk-badge-approved">{L.feasibility.supported} · {scope.feasibility.length - flagged.length}</span>
                      </p>
                      <ul className="mk-flist">
                        {flagged.map(x => (
                          <li key={x.feature_id}>
                            <strong><bdi>{x.feature_id}</bdi></strong>
                            <span className="mk-flist-tags"><span className={`mk-badge mk-badge-${fitTone(x.status)}`}>{L.feasibility[x.status] ?? x.status}</span></span>
                            {x.reason && <small className="mk-muted"><bdi>{x.reason}</bdi></small>}
                          </li>
                        ))}
                      </ul>
                    </>
                  )}
                </section>
                <section className="mk-card">
                  <h2 className="mk-card-title">{c.history} · <bdi>{versions.length}</bdi></h2>
                  <ol className="mk-mini-history" reversed>
                    {[...versions].reverse().slice(0, 5).map(v => (
                      <li key={v.version}>
                        <bdi>v{v.version}</bdi>
                        <span className={`mk-badge mk-type-${v.change_type}`}>{p.versions.types[v.change_type] ?? v.change_type}</span>
                        <small className="mk-muted"><bdi>{v.change_summary}</bdi></small>
                      </li>
                    ))}
                  </ol>
                  <a className="mk-link" href="/versions"><Icon name="history" size={16} />{t.nav.versions}</a>
                </section>
                <section className="mk-card mk-decision">
                  <h2 className="mk-card-title">{c.decision}</h2>
                  <div className="mk-decision-actions">
                    <button type="button" className="mk-btn mk-btn-primary mk-btn-sm" disabled aria-describedby="mk-needs-company"><Icon name="check" size={16} />{c.approve}</button>
                    <button type="button" className="mk-btn mk-btn-ghost mk-btn-sm" disabled aria-describedby="mk-needs-company" title={c.commentHint}><Icon name="pen" size={16} />{c.requestChanges}</button>
                    <button type="button" className="mk-btn mk-btn-danger mk-btn-sm" disabled aria-describedby="mk-needs-company" title={c.reasonHint}><Icon name="close" size={16} />{c.decline}</button>
                  </div>
                  <ul className="mk-hints"><li>{c.requestChanges}: {c.commentHint}</li><li>{c.decline}: {c.reasonHint}</li></ul>
                </section>
              </div>
            </div>
          )}
        {spec && session && <ProjectJourney state={session.state} />}
      </section>

      <div className="mk-two">
        <section className="mk-card">
          <h2 className="mk-card-title">{c.onboarding}</h2>
          <dl className="mk-facts">
            <div><dt>{c.catalog}</dt><dd className="mk-muted">{c.catalogBody}</dd></div>
            <div><dt>{c.rates}</dt><dd><button type="button" className="mk-btn mk-btn-ghost mk-btn-xs" disabled aria-describedby="mk-needs-company">{c.rates}</button></dd></div>
          </dl>
        </section>
        <NeedsCard id="mk-needs-company" items={f.needs.company} />
      </div>
    </div>
  );
}

export default function CompanyPage() {
  return <AppShell active="company"><Company /></AppShell>;
}
