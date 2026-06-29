import type { GameSetup, ActionResult, HintResult, NPCResult, GameState } from './types'

const BASE = '/api'

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export const generateGame = (setup: GameSetup) =>
  post<{ success: boolean; game_id: string; game_state: GameState; opening_cinematic: string; backstory: string }>('/generate', { setup })

export const takeAction = (game_id: string, action: string) =>
  post<ActionResult>('/action', { game_id, action })

export const getHint = (game_id: string, hint_level: number, puzzle_id?: string) =>
  post<HintResult>('/hint', { game_id, hint_level, puzzle_id })

export const interactNPC = (game_id: string, npc_id: string, message: string) =>
  post<NPCResult>('/npc', { game_id, npc_id, message })

export const getGameState = (game_id: string) =>
  get<GameState>(`/state/${game_id}`)

export const getEndings = (game_id: string) =>
  get<{ endings: Record<string, { title: string; description: string }>; current_ending: string | null }>(`/endings/${game_id}`)
