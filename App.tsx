import { useState, useCallback } from 'react'
import { GameSetup as GameSetupForm } from './components/GameSetup'
import { LoadingGame } from './components/LoadingGame'
import { OpeningCinematic } from './components/OpeningCinematic'
import { GameRoom } from './components/GameRoom'
import { GameOver } from './components/GameOver'
import { generateGame, takeAction, getHint, interactNPC, getEndings } from './api'
import type { AppView, GameSetup, GameState, LogEntry } from './types'

export default function App() {
  const [view, setView] = useState<AppView>('setup')
  const [setup, setSetup] = useState<GameSetup | null>(null)
  const [gameState, setGameState] = useState<GameState | null>(null)
  const [gameId, setGameId] = useState<string | null>(null)
  const [cinematic, setCinematic] = useState('')
  const [briefing, setBriefing] = useState('')
  const [log, setLog] = useState<LogEntry[]>([])
  const [actionLoading, setActionLoading] = useState(false)
  const [endings, setEndings] = useState<Record<string, { title: string; description: string }>>({})
  const [achievement, setAchievement] = useState<string | null>(null)
  const [generationError, setGenerationError] = useState('')

  const addLog = useCallback((type: LogEntry['type'], text: string, speaker?: string) => {
    setLog(prev => [...prev, { type, text, timestamp: Date.now(), speaker }])
  }, [])

  const handleStart = async (s: GameSetup) => {
    setSetup(s)
    setView('loading')
    setGenerationError('')
    try {
      const res = await generateGame(s)
      setGameId(res.game_id)
      setGameState(res.game_state)
      setCinematic(res.opening_cinematic)
      setBriefing(res.game_state.mission_briefing)
      // Initialize game log with room description
      setLog([{
        type: 'system',
        text: `${res.game_state.game_title} — Mission begins.`,
        timestamp: Date.now(),
      }, {
        type: 'narrative',
        text: res.game_state.current_room.description,
        timestamp: Date.now(),
      }, {
        type: 'atmosphere',
        text: res.game_state.current_room.atmosphere,
        timestamp: Date.now(),
      }])
      setView('cinematic')
    } catch (e) {
      setGenerationError(String(e))
      setView('setup')
    }
  }

  const handleAction = async (action: string) => {
    if (!gameId || !gameState || actionLoading) return
    addLog('action', action)
    setActionLoading(true)
    try {
      const res = await takeAction(gameId, action)
      setGameState(res.game_state)

      if (res.narrative) addLog('narrative', res.narrative)
      if (res.atmosphere_note) addLog('atmosphere', res.atmosphere_note)
      if (res.npc_dialogue && res.npc_speaking) {
        const npcName = res.game_state.available_npcs.find(n => n.id === res.npc_speaking)?.name ?? res.npc_speaking
        addLog('npc', res.npc_dialogue, npcName)
      }
      for (const clue of res.clues_discovered ?? []) addLog('clue', clue)
      if (res.achievement_unlocked) {
        addLog('achievement', res.achievement_unlocked.replace(/_/g, ' '))
        setAchievement(res.achievement_unlocked)
        setTimeout(() => setAchievement(null), 3000)
      }
      if (res.hint_at_failure) addLog('hint', res.hint_at_failure)

      if (res.game_complete) {
        const endingRes = await getEndings(gameId).catch(() => ({ endings: {}, current_ending: null }))
        setEndings(endingRes.endings)
        setTimeout(() => setView('gameover'), 2000)
      }
    } catch (e) {
      addLog('system', `Error: ${String(e)}`)
    } finally {
      setActionLoading(false)
    }
  }

  const handleHint = async (level: number, puzzleId?: string) => {
    if (!gameId || !gameState || actionLoading) return
    setActionLoading(true)
    try {
      const res = await getHint(gameId, level, puzzleId)
      setGameState(res.game_state)
      addLog('hint', `[${res.puzzle_name ?? 'Hint'}] ${res.flavor_intro} — ${res.hint_text}`)
      if (res.encouragement) addLog('atmosphere', res.encouragement)
    } catch (e) {
      addLog('system', `Hint system unavailable: ${String(e)}`)
    } finally {
      setActionLoading(false)
    }
  }

  const handleNPC = async (npcId: string, message: string) => {
    if (!gameId || !gameState || actionLoading) return
    const npcName = gameState.available_npcs.find(n => n.id === npcId)?.name ?? npcId
    addLog('action', `[To ${npcName}]: ${message}`)
    setActionLoading(true)
    try {
      const res = await interactNPC(gameId, npcId, message)
      setGameState(res.game_state)
      if (res.dialogue) addLog('npc', res.dialogue, npcName)
      if (res.hint_given) addLog('clue', `[${npcName}] ${res.hint_given}`)
      if (res.action) addLog('atmosphere', `${npcName} ${res.action}`)
    } catch (e) {
      addLog('system', `Communication error: ${String(e)}`)
    } finally {
      setActionLoading(false)
    }
  }

  const handleNewGame = () => {
    setView('setup')
    setGameState(null)
    setGameId(null)
    setLog([])
    setEndings({})
    setCinematic('')
    setBriefing('')
    setSetup(null)
  }

  return (
    <div className="h-screen flex flex-col overflow-hidden">
      {/* Achievement popup */}
      {achievement && (
        <div className="fixed top-4 left-1/2 -translate-x-1/2 z-50 achievement-pop">
          <div className="px-5 py-3 rounded-xl border border-purple-500/40 bg-purple-900/80 text-purple-200 text-sm font-semibold shadow-2xl backdrop-blur-sm">
            ★ Achievement: {achievement.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
          </div>
        </div>
      )}

      {view === 'setup' && (
        <GameSetupForm onStart={handleStart} loading={false} />
      )}

      {view === 'loading' && setup && (
        <>
          <LoadingGame theme={setup.theme} />
          {generationError && (
            <div className="fixed bottom-4 left-4 right-4 bg-red-900/80 border border-red-500/40 rounded-xl p-4 text-sm text-red-200">
              Error: {generationError}
            </div>
          )}
        </>
      )}

      {view === 'cinematic' && gameState && (
        <OpeningCinematic
          title={gameState.game_title}
          cinematic={cinematic}
          briefing={briefing}
          onStart={() => setView('game')}
        />
      )}

      {view === 'game' && gameState && (
        <GameRoom
          gameState={gameState}
          log={log}
          onAction={handleAction}
          onHint={handleHint}
          onNPC={handleNPC}
          loading={actionLoading}
        />
      )}

      {view === 'gameover' && gameState && (
        <GameOver
          gameState={gameState}
          endings={endings}
          onNewGame={handleNewGame}
        />
      )}
    </div>
  )
}
