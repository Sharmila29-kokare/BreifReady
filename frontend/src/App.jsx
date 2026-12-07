
import { useState } from 'react'
import './App.css'

function App() {
  const [request, setRequest] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [brief, setBrief] = useState('')
  const [checkedItems, setCheckedItems] = useState([])
  const [copyStatus, setCopyStatus] = useState('')

  async function analyzeRequest() {
    if (!request.trim()) {
      alert('Please paste a client project request first.')
      return
    }

    setLoading(true)
    setResult(null)
    setBrief('')
    setCheckedItems([])
    setCopyStatus('')

    try {
      const response = await fetch('https://briefready-backend-sst1.onrender.com/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ request })
      })

      if (!response.ok) {
        throw new Error('Analysis failed')
      }

      const data = await response.json()

      setResult(data)
      setBrief(data.brief || '')
    } catch (error) {
      console.error(error)
      alert('Could not connect to BriefReady backend. Check whether the backend is running.')
    } finally {
      setLoading(false)
    }
  }

  function toggleChecklist(index) {
    setCheckedItems(previous =>
      previous.includes(index)
        ? previous.filter(item => item !== index)
        : [...previous, index]
    )
  }

  async function copyBrief() {
    try {
      await navigator.clipboard.writeText(brief)
      setCopyStatus('Project brief copied successfully!')
    } catch (error) {
      setCopyStatus('Copy failed. Please select and copy the text manually.')
    }
  }

  const checklist = result?.checklist || []

  return (
    <div className="app">

      <nav className="navbar">
        <div className="brand">
          <div className="brand-icon">B</div>
          <span className="brand-name">BriefReady</span>
        </div>

        <span className="tagline">Clarity Before Code.</span>
      </nav>

      <main className="main">

        <section className="hero">
          <span className="eyebrow">
            REQUIREMENT CLARIFICATION PLATFORM
          </span>

          <h1>
            Turn unclear ideas into <span>clear briefs.</span>
          </h1>

          <p>
            Paste your client's project request. Discover what's confirmed,
            what's unclear and what still needs to be asked.
          </p>
        </section>

        <section className="input-card">
          <div className="card-heading">
            <div>
              <h2>Project request</h2>
              <p>Paste the original message from your client below.</p>
            </div>
            <span className="step-label">STEP 01</span>
          </div>

          <textarea
            className="request-box"
            value={request}
            onChange={(e) => setRequest(e.target.value)}
            placeholder="Example: Build a modern e-commerce website. It should have product pages and an easy checkout..."
          />

          <div className="input-footer">
            <span>{request.length} characters</span>

            <button
              className="clear-button"
              onClick={() => setRequest('')}
              disabled={loading}
            >
              Clear
            </button>
          </div>

          <button
            className="analyze-button"
            onClick={analyzeRequest}
            disabled={loading}
          >
            {loading ? 'Analysing...' : '✦ Analyse Request'}
          </button>
        </section>

        {result && (
          <section className="results">

            <div className="results-heading">
              <span className="eyebrow">ANALYSIS COMPLETE</span>
              <h2>Analysis results</h2>
              <p className="result-note">
                Review the findings and verify them against the original request.
              </p>
            </div>

            <div className="result-grid">
              {['confirmed', 'unclear', 'missing'].map(category => (
                <div className={`result-card ${category}`} key={category}>
                  <h3>{category.toUpperCase()}</h3>

                  {(result[category] || []).map((item, index) => (
                    <div className="finding" key={index}>
                      <strong>
                        {typeof item === 'string' ? item : item.text}
                      </strong>

                      {typeof item === 'object' && item.evidence && (
                        <p>Evidence: "{item.evidence}"</p>
                      )}

                      {typeof item === 'object' && item.reason && (
                        <p>{item.reason}</p>
                      )}
                    </div>
                  ))}

                  {(result[category] || []).length === 0 && (
                    <p>No items identified.</p>
                  )}
                </div>
              ))}
            </div>

            <div className="brief-section">
              <h2>Editable project brief</h2>

              <p className="result-note">
                Edit the generated brief before sharing it with your client.
              </p>

              <textarea
                className="brief-editor"
                value={brief}
                onChange={(e) => setBrief(e.target.value)}
                placeholder="Your generated project brief will appear here."
              />

              <button
                className="analyze-button"
                onClick={copyBrief}
                disabled={!brief}
              >
                Copy project brief
              </button>

              {copyStatus && (
                <p role="status" className="result-note">
                  {copyStatus}
                </p>
              )}
            </div>

            <div className="checklist-section">
              <h2>Deliverables checklist</h2>

              <p className="result-note">
                Track the requirements that have been reviewed or completed.
              </p>

              <div className="checklist-items">
                {checklist.map((item, index) => (
                  <label className="check-item" key={index}>
                    <input
                      type="checkbox"
                      checked={checkedItems.includes(index)}
                      onChange={() => toggleChecklist(index)}
                    />
                    <span>
                      {typeof item === 'string' ? item : item.text}
                    </span>
                  </label>
                ))}
              </div>

              <p className="result-note">
                {checkedItems.length} of {checklist.length} tasks completed
              </p>
            </div>

            <div className="questions-section">
              <h2>Questions for the client</h2>

              <p className="result-note">
                Ask these questions to clarify unresolved decisions.
              </p>

              {(result.questions || []).map((item, index) => (
                <div className="finding question-item" key={index}>
                  <strong>
                    {typeof item === 'string' ? item : item.question}
                  </strong>

                  {typeof item === 'object' && item.priority && (
                    <p>Priority: {item.priority}</p>
                  )}
                </div>
              ))}
            </div>

          </section>
        )}
      </main>

      <footer>
        BriefReady © 2026 · Clarity Before Code.
      </footer>

    </div>
  )
}

export default App
