import { useEffect, useState } from 'react'
import { ArrowDown, ArrowRight, ArrowUpRight, Building2, Check, Compass, FileText, History, Mail, MapPin, UserRound } from 'lucide-react'
import { exampleFounder, exampleProfile } from './demo'

export function Brand() {
  return <a className="brand" href="/" aria-label="Introd home"><span className="brand-mark"><ArrowUpRight size={19} strokeWidth={2.6} /></span>introd<span className="brand-dot">.</span></a>
}

const steps = [
  { id: 'background', title: 'Add your background', icon: UserRound, heading: 'Start with what you’ve done.', description: 'Tell Introd what you’ve worked on and where you want to go. Review the facts before they shape your recommendations.' },
  { id: 'matches', title: 'Find relevant founders', icon: Compass, heading: 'See why a founder fits.', description: 'Explore Indian startup founders ranked against your background. Open a profile to see the work behind the match.' },
  { id: 'introduction', title: 'Write an introduction', icon: Mail, heading: 'Give them a reason to reply.', description: 'Start from a concrete connection, then edit the subject and message so they sound like you.' },
  { id: 'outcomes', title: 'Save drafts', icon: History, heading: 'Pick up where you left off.', description: 'Reopen a saved introduction from your workspace whenever you sign in.' },
]

function FounderMatchPreview() {
  return (
    <div className="hero-visual">
      <img className="hero-photo" src="/studio.webp" alt="" width="1122" height="1402" fetchPriority="high" />
      <a className="hero-match" href="#matches">
        <span className="hero-match-icon"><Compass size={22} /></span>
        <span className="hero-match-copy">
          <span className="hero-match-label">Example founder match</span>
          <strong>{exampleFounder.name} <span>· {exampleFounder.company}</span></strong>
          <span>Your on-device project overlaps with the startup’s edge computing focus.</span>
        </span>
        <ArrowDown size={18} className="hero-match-arrow" />
      </a>
    </div>
  )
}

function StepExample({ index }: { index: number }) {
  switch (index) {
    case 0: return (
      <div className="example">
        <div className="example-label"><FileText size={18} /> {exampleProfile.name}’s example profile</div>
        <dl className="example-facts">
          <div><dt>Project</dt><dd>On-device inference prototype</dd></div>
          <div><dt>Target role</dt><dd>{exampleProfile.goal}</dd></div>
          <div><dt>Interests</dt><dd>Deep learning and edge computing</dd></div>
        </dl>
      </div>
    )
    case 1: return (
      <div className="example match-example">
        <div className="example-label"><Building2 size={18} /> {exampleFounder.company}</div>
        <p className="example-person">{exampleFounder.name}</p>
        <p className="example-location"><MapPin size={15} /> {exampleFounder.city}</p>
        <div className="match-evidence">
          <div><strong>Your project</strong><p>On-device inference prototype</p></div>
          <div><strong>Startup focus</strong><p>Edge computing</p></div>
        </div>
        <a className="text-link" href={exampleFounder.source} target="_blank" rel="noreferrer">View company source <ArrowUpRight size={15} /></a>
      </div>
    )
    case 2: return (
      <div className="example mail-example">
        <div className="example-label"><Mail size={18} /> Draft introduction</div>
        <strong>On-device ML and {exampleFounder.company}</strong>
        <p>Hi {exampleFounder.name.split(' ')[0]}, I built an on-device inference prototype and came across {exampleFounder.company} while exploring teams working on edge computing. Would you be open to a short conversation about what your team is building?</p>
      </div>
    )
    default: return (
      <div className="example activity-example">
        <div className="example-label"><History size={18} /> Recent activity</div>
        <div className="activity-example-row">
          <div><strong>On-device ML and {exampleFounder.company}</strong><p>{exampleFounder.name} · {exampleFounder.company}</p></div>
          <span className="outcome-label"><Check size={16} /> Draft saved</span>
        </div>
      </div>
    )
  }
}

export function Landing() {
  const [active, setActive] = useState(0)

  useEffect(() => {
    function updateSection() {
      const current = steps.findLastIndex(step => {
        const section = document.getElementById(step.id)
        return section && section.getBoundingClientRect().top <= window.innerHeight * 0.48
      })
      setActive(Math.max(current, 0))
    }
    updateSection()
    window.addEventListener('scroll', updateSection, { passive: true })
    window.addEventListener('resize', updateSection)
    return () => {
      window.removeEventListener('scroll', updateSection)
      window.removeEventListener('resize', updateSection)
    }
  }, [])

  return <>
    <header className="site-header landing-header">
      <div className="container header-inner">
        <Brand />
        <nav aria-label="Main">
          <a className="header-link" href="#workflow">How it works</a>
          <a className="header-link" href="/founders">Founder directory</a>
          <a className="button button-small button-outline" href="/profile">Open workspace <ArrowUpRight size={16} /></a>
        </nav>
      </div>
    </header>
    <main id="main-content" tabIndex={-1}>
      <section className="container hero" aria-labelledby="hero-title">
        <div className="hero-copy">
          <p className="eyebrow"><span /> STARTUP OUTREACH IN INDIA</p>
          <h1 id="hero-title">Find your way<br /> <em>into startups.</em></h1>
          <p className="hero-description">Find Indian startup founders whose work connects to yours. Write a personal introduction grounded in what you have in common.</p>
          <div className="hero-actions"><a className="button button-primary" href="/profile">Build my profile <ArrowUpRight size={18} /></a><a className="text-link" href="#workflow">See how it works <ArrowDown size={16} /></a></div>
        </div>
        <FounderMatchPreview />
      </section>
      <section className="workflow" id="workflow" aria-labelledby="workflow-title">
        <div className="container">
          <div className="workflow-layout">
            <div className="workflow-aside">
              <div className="section-heading">
                <p className="eyebrow"><span /> HOW IT WORKS</p>
                <h2 id="workflow-title">From profile to a <em>first conversation.</em></h2>
              </div>
              <nav className="step-index" aria-label="Workflow steps">
                {steps.map(({ id, title, icon: Icon }, index) => (
                  <a key={id} href={`#${id}`} aria-current={index === active ? 'step' : undefined}>
                    <Icon size={19} /><span>{title}</span><ArrowDown className="step-arrow" size={16} />
                  </a>
                ))}
              </nav>
            </div>
            <div className="step-panels">
              {steps.map((step, index) => (
                <article className="step-panel" id={step.id} key={step.id}>
                  <h3>{step.heading}</h3>
                  <p>{step.description}</p>
                  <StepExample index={index} />
                </article>
              ))}
            </div>
          </div>
        </div>
      </section>
      <section className="closing">
        <div className="container closing-inner">
          <h2>Who would you like to meet?</h2>
          <a className="button button-primary" href="/profile">Build my profile <ArrowRight size={18} /></a>
        </div>
      </section>
    </main>
    <footer className="site-footer"><div className="container footer-inner"><Brand /><a className="text-link" href="#workflow">How it works <ArrowUpRight size={16} /></a></div></footer>
  </>
}
