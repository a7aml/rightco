import { useEffect, useState } from 'react'
import * as api from '../api/profile'
import type { Profile, TopicName } from '../api/profile'
import { messageOf } from '../errors'

interface Loaded {
  id: string
  profile: Profile
  /** Topics that changed since the last load, which are the only ones to animate. */
  fresh: TopicName[]
}

function findChanges(before: Profile, after: Profile): TopicName[] {
  const changed = after.topics.filter((topic) => {
    const old = api.findTopic(before, topic.topic)
    return old?.summary !== topic.summary || old.understanding !== topic.understanding
  })
  return changed.map((topic) => topic.topic)
}

/** Loads the profile, and again whenever `version` changes. Loads nothing without an id. */
export function useProfile(id: string | null, version: string) {
  const [loaded, setLoaded] = useState<Loaded | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (!id) return
    let outdated = false
    api.getProfile(id).then(
      (profile) => {
        if (outdated) return
        setError(null)
        setLoaded((before) => ({
          id,
          profile,
          fresh: before?.id === id ? findChanges(before.profile, profile) : [],
        }))
      },
      (failure) => {
        if (!outdated) setError(messageOf(failure))
      },
    )
    return () => {
      outdated = true
    }
  }, [id, version, attempt])

  const change = (update: (profile: Profile) => Profile) =>
    setLoaded((now) => now && { ...now, profile: update(now.profile), fresh: [] })

  /** The user has seen this topic change. */
  const settle = (name: TopicName) =>
    setLoaded((now) => now && { ...now, fresh: now.fresh.filter((topic) => topic !== name) })

  async function save(name: TopicName, summary: string) {
    if (!id) return
    await api.saveSummary(id, name, summary)
    change((profile) => ({
      ...profile,
      confirmed: false,
      topics: profile.topics.map((t) => (t.topic === name ? { ...t, summary } : t)),
    }))
    // Also replaces a load that began before the edit and would bring the old text back.
    setAttempt((n) => n + 1)
  }

  async function confirm() {
    if (!id) return
    await api.confirmProfile(id)
    change((profile) => ({ ...profile, confirmed: true }))
  }

  const current = loaded?.id === id ? loaded : null
  return {
    profile: current?.profile ?? null,
    fresh: current?.fresh ?? [],
    settle,
    error,
    save,
    confirm,
    retry: () => {
      setError(null)
      setAttempt((n) => n + 1)
    },
  }
}

export type ProfileState = ReturnType<typeof useProfile>
