// The text and all navigation remain available without this enhancement.
const labels = document.body.dataset
for (const snippet of document.querySelectorAll('.snippet')) {
  const button = document.createElement('button')
  const code = snippet.querySelector('code')
  button.type = 'button'
  button.textContent = labels.copy
  button.setAttribute('aria-live', 'polite')
  snippet.querySelector('.snippet-bar').append(button)
  let reset
  button.addEventListener('click', async () => {
    clearTimeout(reset)
    try {
      await navigator.clipboard.writeText(code.textContent)
      button.textContent = labels.copied
    } catch {
      const selection = window.getSelection()
      const range = document.createRange()
      range.selectNodeContents(code)
      selection.removeAllRanges()
      selection.addRange(range)
      button.textContent = labels.selected
    }
    reset = setTimeout(() => { button.textContent = labels.copy }, 3200)
  })
}

const languages = document.querySelector('.languages')
document.addEventListener('click', event => {
  if (!languages.contains(event.target)) languages.open = false
})
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && languages.open) {
    languages.open = false
    languages.querySelector('summary').focus()
  }
})

const steps = [...document.querySelectorAll('.contents li a')]
if (steps.length) {
  // The illustrated shortcuts already give small screens a way into the guide.
  const index = document.querySelector('.step-index')
  if (window.innerWidth <= 830) index.open = false
  const sections = steps.map(link => document.getElementById(link.hash.slice(1)))
  let active
  function markStep() {
    const bottom = document.documentElement.scrollHeight - window.innerHeight
    const here = window.scrollY >= bottom - 2 ? sections.length - 1
      : sections.reduce((index, section, i) =>
        section.getBoundingClientRect().top <= 90 ? i : index, -1)
    if (steps[here] === active) return
    active?.removeAttribute('aria-current')
    active = steps[here]
    active?.setAttribute('aria-current', 'location')
  }
  markStep()
  window.addEventListener('scroll', markStep, { passive: true })
  window.addEventListener('resize', markStep)
}
