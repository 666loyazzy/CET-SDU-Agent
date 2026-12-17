import corpus from './corpus.json'

// Both training modes use the same level, exam session, set and original text.
export default corpus.map(({ id, title, book, year, month, set, page, sentences }) => ({
  id,
  topic: title,
  paper: { book, year, month, set, page },
  sentences: sentences.map(({ zh, focus, options }) => ({
    zh,
    focus,
    en: options[1].en,
    idea: options[1].idea,
    note: options[1].reason
  }))
}))
