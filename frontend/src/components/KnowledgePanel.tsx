import { useEffect, useState } from 'react'
import { getKnowledge } from '../api/conversations'
import type { Knowledge } from '../api/conversations'

interface Props {
  conversationId: string
  messageCount: number
}

/** Developer view of what the agent has learned. Shown only with ?dev in the URL. */
export function KnowledgePanel({ conversationId, messageCount }: Props) {
  const [knowledge, setKnowledge] = useState<Knowledge | null>(null)

  useEffect(() => {
    getKnowledge(conversationId).then(setKnowledge, () => setKnowledge(null))
  }, [conversationId, messageCount])

  if (!knowledge) return null
  return (
    <aside className="knowledge" aria-label="What the agent has learned">
      <h2>What the agent knows</h2>
      {knowledge.contradictions.map((item) => (
        <section key={item.id} className="contradiction">
          <h3>Contradiction, {item.resolution ? 'resolved' : 'open'}</h3>
          <p>
            “{item.first_statement}” vs. “{item.second_statement}”
          </p>
          {item.resolution && <p>{item.resolution}</p>}
        </section>
      ))}
      {knowledge.topics.map((topic) => (
        <section key={topic.topic}>
          <h3>
            {topic.topic.replaceAll('_', ' ')} <small>{topic.understanding}</small>
          </h3>
          {topic.summary && <p>{topic.summary}</p>}
          <ul>
            {topic.facts.map((fact, index) => (
              <li key={index}>{fact}</li>
            ))}
          </ul>
          {topic.missing.length > 0 && <p className="missing">Missing: {topic.missing.join('; ')}</p>}
        </section>
      ))}
    </aside>
  )
}
