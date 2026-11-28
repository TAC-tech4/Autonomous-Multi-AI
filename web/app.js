import { previewDocument } from './preview-data.js'

const $ = id => document.getElementById(id)
const local = !location.hostname.endsWith('.github.io')
const labels = {queued:'已入列',running:'執行中',paused:'已暫停',failed:'需處理',cancelled:'已取消',completed:'已完成',
  plan:'擬定方案',counter:'審議方案',research:'研究',write:'開發',review:'程式審查',test:'瀏覽器測試',repair:'修復',repair2:'再次修復',retest:'回歸測試',retest2:'第二次回歸測試',version:'Git 版本'}
let id = new URL(location.href).searchParams.get('job')
let data, snapshot, activeJob, busy = false
let listKey, detailKey

function node(kind, text, className) {
  const element = document.createElement(kind)
  if (text !== undefined) element.textContent = text
  if (className) element.className = className
  return element
}
function anchor(text, href) {
  const link = node('a', text)
  link.href = href
  link.target = '_blank'
  link.rel = 'noopener noreferrer'
  return link
}
async function request(path, body) {
  const opts = body ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)} : {cache:'no-store'}
  const result = await fetch(path,opts)
  const content = await result.json()
  if (!result.ok) throw Error(content.error || '讀取失敗')
  return content
}
function updateSelection() {
  $('title-label').hidden = Boolean($('base').value)
  $('title').required = !$('base').value
}
$('base').addEventListener('change',updateSelection)
function selectJob(key) {
  id = key
  const url = new URL(location.href)
  url.searchParams.set('job',key)
  history.replaceState({},'',url)
  detailKey = null
  refresh()
}
$('request').addEventListener('submit',async event => {
  event.preventDefault()
  const option = $('base').selectedOptions[0]
  const submit = event.submitter
  submit.disabled = true
  try {
    const result = await request('./api/jobs',{title:$('title').value,brief:$('brief').value,
      project:option.dataset.project,base:option.value})
    $('brief').value = ''
    $('notice').textContent = '需求已送入佇列'
    selectJob(result.id)
  } catch(error) {
    $('notice').textContent = error.message
  } finally {
    submit.disabled = false
  }
})
function renderList() {
  if (!id && data.jobs.length) id = data.jobs[0].id
  const stamp = JSON.stringify([id,data])
  if (stamp === listKey) return
  listKey = stamp
  const name = key => data.projects.find(p=>p.id===key)?.title || '專案'
  $('jobs').replaceChildren(...data.jobs.map(job => {
    const button = node('button',name(job.project))
    button.type = 'button'
    button.setAttribute('aria-current',String(job.id===id))
    button.append(node('small',`${labels[job.status] || job.status} · ${job.brief.slice(0,64)}`))
    button.onclick = () => selectJob(job.id)
    return button
  }))
  if (data.jobs.length === 0) $('jobs').append(node('p','目前沒有任務'))
  const value = $('base').value
  $('base').replaceChildren(new Option('建立新專案',''),...data.versions.map(version=>{
    const item = new Option(`${name(version.project)} · ${version.commit_sha.slice(0,7)}`,version.id)
    item.dataset.project = version.project
    return item
  }))
  if ([...$('base').options].some(x=>x.value===value)) $('base').value = value
  updateSelection()
}
function eventElement(event) {
  const payload = event.payload
  const block = node('details',undefined,'event')
  const caption = payload.model || (event.kind === 'research' ? '來源' : event.kind === 'test' ? '實際測試' : '工作區')
  block.append(node('summary',`${labels[event.stage] || event.stage} · ${caption}`),node('small',new Date(event.at).toLocaleString()))
  if (payload.content) block.append(node('p',payload.content,'notes'))
  if (payload.usage) block.append(node('small',`輸入 ${payload.usage.prompt_tokens ?? '—'} · 輸出 ${payload.usage.completion_tokens ?? '—'} tokens`))
  if (payload.message) block.append(node('p',labels[payload.message] || payload.message))
  if (Array.isArray(payload)) for (const source of payload) {
    block.append(anchor(source.title,source.url),node('p',source.notes || source.error,'notes'))
  }
  if (event.kind === 'test') {
    block.append(node('p',payload.failures?.length ? payload.failures.join('；') : '通過'))
    if (payload.checks) {
      block.append(node('pre',JSON.stringify(payload.checks,null,2)))
      block.append(anchor('檢查瀏覽器截圖',`./evidence/${event.job}/${event.stage}.png`))
    }
  }
  return block
}
function renderDetail(job) {
  const version = job.version
  const stamp = JSON.stringify([job.id,job.status,job.stage,job.control,job.events.length,version?.id])
  if (stamp === detailKey) return
  const formerlyOpened = detailKey && activeJob === job.id ?
    [...$('detail').querySelectorAll('details')].map((item,i)=>item.open ? i : -1) : []
  detailKey = stamp
  activeJob = job.id
  const detail = $('detail')
  detail.replaceChildren(node('span',`${labels[job.status]} ${labels[job.stage] ? '· '+labels[job.stage] : ''}`,'status'),
    node('h2',data.projects.find(p=>p.id===job.project)?.title || '任務'),node('p',job.brief,'notes'))
  if (job.error) detail.append(node('p',job.error,'notes'))
  const actions = node('div',undefined,'actions')
  if (local) {
    const controls = job.control ? [] : ({queued:['pause','cancel'],running:['pause','cancel'],paused:['resume','cancel'],failed:['resume','cancel']}[job.status] || [])
    for (const action of controls) {
      const button = node('button',({pause:'暫停',resume:'恢復',cancel:'取消'})[action])
      button.onclick = async () => {
        button.disabled = true
        try { await request(`./api/jobs/${job.id}/control`,{action}); refresh() }
        catch(error) {$('notice').textContent=error.message;button.disabled=false}
      }
      actions.append(button)
    }
  }
  if (version) {
    const source = local ? `./source/${version.id}` : `./evidence/${version.id}.txt`
    const preview = local ? `./preview/${version.id}` : `./preview.html?version=${version.id}`
    actions.append(anchor('開啟成果 ↗',preview))
    const code = node('button','查看 index.html')
    code.onclick = async () => {
      const existing = detail.querySelector('pre.source')
      if (existing) { existing.remove(); return }
      try {
        const response=await fetch(source)
        if (!response.ok) throw Error('無法讀取版本檔案')
        actions.after(node('pre',await response.text(),'source'))
      } catch (error) {$('notice').textContent=error.message}
    }
    actions.append(code)
    if (local) {
      const rev = node('button','接續修改')
      rev.onclick = () => {
        $('base').value=version.id
        updateSelection()
        $('brief').focus()
      }
      actions.append(rev)
    }
    detail.append(node('small',`Git ${version.commit_sha.slice(0,12)}`),actions)
    const frame = node('iframe')
    frame.title = '隔離的生成成果'
    frame.setAttribute('sandbox','')
    if (local) frame.src = preview
    else previewDocument(version.id).then(result => { frame.srcdoc = result }).catch(error => {
      if (frame.isConnected) $('notice').textContent=error.message
    })
    detail.append(frame)
  } else detail.append(actions)
  for (const [index,event] of job.events.entries()) {
    const block = eventElement(event)
    if (formerlyOpened.includes(index)) block.open = true
    detail.append(block)
  }
}
async function refresh() {
  if (busy) return
  busy = true
  try {
    if (!local && !snapshot) snapshot=await request('./evidence/workspace.json')
    data = local ? await request('./api') : snapshot
    renderList()
    if (id) {
      const wanted = id
      const job = local ? await request('./api/jobs/'+encodeURIComponent(wanted)) : snapshot.details[wanted]
      if (job && id===wanted) renderDetail(job)
    } else $('empty').textContent='提交自然語言需求後，這裡會顯示模型與測試紀錄。'
  } catch(error) {
    $('notice').textContent=error.message
    const empty=$('empty')
    if (empty) empty.textContent='目前無法讀取任務。'
  } finally { busy=false }
}
$('mode').textContent=local ? '私有雲端工作區' : '公開驗收紀錄';
$('request').hidden=!local;
$('resume').hidden=local;
refresh();
if (local) setInterval(refresh,3500)
