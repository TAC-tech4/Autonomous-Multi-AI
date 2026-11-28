export async function previewDocument(id) {
  if (!/^[a-f0-9]{32}$/.test(id)) throw Error('找不到成果版本')
  const response = await fetch('./evidence/'+id+'.txt')
  if (!response.ok) throw Error('無法讀取該版本')
  const content = await response.text()
  if (!content.startsWith('<!doctype html>')) throw Error('版本資料格式錯誤')
  const policy = "default-src 'none'; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'"
  return content.replace('<head>',`<head><meta http-equiv="Content-Security-Policy" content="${policy}">`)
}
