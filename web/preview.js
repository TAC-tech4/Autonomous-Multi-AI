import { previewDocument } from './preview-data.js'

const message = document.getElementById('message')
const frame = document.querySelector('iframe')
try {
  frame.srcdoc = await previewDocument(new URL(location.href).searchParams.get('version'))
  frame.hidden = false
  message.hidden = true
} catch (error) {
  message.textContent = error.message
}
