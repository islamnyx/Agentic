const edit = document.getElementById('edit')
const printExamples = document.getElementById('print')
const fields = document.querySelectorAll('[data-copy]')
const output = document.querySelector('output')
let editing = false

function setEditing(value) {
  editing = value
  for (const field of fields) field.contentEditable = editing ? 'true' : 'false'
  edit.textContent = editing ? 'Finish editing' : 'Edit text'
  edit.setAttribute('aria-pressed', String(editing))
  document.querySelector('.actions p').textContent = editing
    ? 'Click any outlined text on the cover or examples. Keep the copy short and check the fit before printing.'
    : 'Edit the cover and the three examples below. Print to PDF to keep your changes. Reload to reset.'
}

edit.addEventListener('click', () => setEditing(!editing))
for (const field of fields) {
  field.addEventListener('paste', event => {
    event.preventDefault()
    document.execCommand('insertText', false, event.clipboardData.getData('text/plain'))
  })
}

printExamples.addEventListener('click', () => {
  setEditing(false)
  output.textContent = ''
  for (const sheet of document.querySelectorAll('.example .sheet')) {
    const outer = sheet.getBoundingClientRect()
    for (const field of sheet.querySelectorAll('[data-copy]')) {
      const box = field.getBoundingClientRect()
      if (box.bottom > outer.bottom || box.right > outer.right || field.scrollWidth > field.clientWidth + 2) {
        output.textContent = 'Some text no longer fits. Shorten the copy and try again.'
        setEditing(true)
        field.focus()
        return
      }
    }
  }
  document.body.classList.add('examplesOnly')
  window.print()
})
window.addEventListener('afterprint', () => document.body.classList.remove('examplesOnly'))
