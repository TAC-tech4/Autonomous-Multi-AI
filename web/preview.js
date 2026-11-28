const id = new URL(location.href).searchParams.get('version')
const message=document.getElementById('message')
const frame=document.querySelector('iframe')
if (/^[a-f0-9]{32}$/.test(id)) {
  try {
    const response=await fetch('./evidence/'+id+'.txt')
    if (!response.ok) throw Error('無法讀取該版本')
    const content=await response.text()
    if (!content.startsWith('<!doctype html>')) throw Error('版本資料格式錯誤')
    frame.srcdoc=content.replace('<head>','<head><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; form-action \'none\'; base-uri \'none\'">')
    frame.hidden=false
    message.hidden=true
  } catch(error) {message.textContent=error.message}
} else message.textContent='找不到成果版本'
