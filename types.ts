export type AppView = 'setup' | 'cinematic' | 'loading' | 'game' | 'gameover'

export interface GameSetup {
  theme: string
  difficulty: string
  num_players: number
  duration_minutes: number
  story_preference: string
}

export interface RoomObject {
  name: string
  description: string
  is_takeable: boolean
  hidden: boolean
  contains_clue: boolean
  clue_text: string
}

export interface RoomState {
  id: string
  name: string
  description: string
  atmosphere: string
  connections: Record<string, string | null>
  objects: RoomObject[]
}

export interface PuzzleSnapshot {
  id: string
  name: string
  type: string
  description: string
  flavor_text: string
  is_solved: boolean
  required_items: string[]
}

export interface NPCSnapshot {
  id: string
  name: string
  description: string
  initial_dialogue: string
}

export interface AvailableNPC {
  id: string
  name: string
  room_id: string
}

export interface ActionHistoryEntry {
  action: string
  result: string | boolean
  puzzle_id?: string
  item?: string
  room?: string
}

export interface GameState {
  game_id: string
  current_room: RoomState
  inventory: string[]
  solved_puzzles: string[]
  discovered_clues: string[]
  visited_rooms: string[]
  hint_usage: number
  achievements: string[]
  is_complete: boolean
  ending_type: string | null
  elapsed_seconds: number
  remaining_seconds: number
  puzzles_in_room: PuzzleSnapshot[]
  npcs_in_room: NPCSnapshot[]
  action_history: ActionHistoryEntry[]
  game_title: string
  mission_briefing: string
  win_condition: string
  total_rooms: number
  total_puzzles: number
  total_npcs: number
  available_npcs: AvailableNPC[]
}

export interface ActionResult {
  narrative: string
  atmosphere_note?: string
  room_changed?: boolean
  new_room_id?: string
  items_gained?: string[]
  items_lost?: string[]
  puzzle_solved?: string
  clues_discovered?: string[]
  npc_speaking?: string
  npc_dialogue?: string
  game_complete?: boolean
  ending_type?: string
  ending_title?: string
  achievement_unlocked?: string
  action_succeeded: boolean
  hint_at_failure?: string
  game_state: GameState
}

export interface HintResult {
  hint_text: string
  hint_level: number
  flavor_intro: string
  follow_up_available: boolean
  encouragement: string
  puzzle_name?: string
  game_state: GameState
}

export interface NPCResult {
  dialogue: string
  emotion: string
  action?: string
  secret_revealed?: string
  hint_given?: string
  relationship_change: string
  opens_new_topic?: string
  game_state: GameState
}

export interface LogEntry {
  type: 'action' | 'narrative' | 'hint' | 'npc' | 'system' | 'clue' | 'achievement' | 'atmosphere'
  text: string
  timestamp: number
  speaker?: string
}
