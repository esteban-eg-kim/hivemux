export type Reading = {
  tokens: number
  window: number
  fiveHour?: number
  week?: number
  weekResets?: string
}

export type Pane = {
  role: string
  diet: string
  lang: string
  // English -> the screen's language, for languages beyond Korean and English (share/lang/XX.json)
  // 영어 -> 화면 언어. 한국어와 영어 밖의 언어용 (share/lang/XX.json)
  words: Record<string, string>
}

declare module 'claude-code' {
  interface PluginState {
    hivemux: { reading: Reading | null; pane: Pane | null }
  }
}
